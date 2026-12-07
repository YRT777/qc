"""v3 交叉配对 planner：从 rp.plan 的 420 原子 kernel 出发做交叉配对。

结果目标：≤210 个交叉乘积 term（每 term 恰 2 factors (h,l)，方向 = dir1|dir2），
分到两级 stage（S0=[1..11], S1=[1,2,4,5,6,7,8,12..15]），
产出与 build_overlap 兼容的 stage_terms，然后真编电路数 T。

结构：
  kernel = (h, l, direction)：rp.plan 的 factors 原子（h 85 位掩码，l 15 位单位向量）
  配对约束：l1, l2 的非零位必须都属于同一 stage 的 indices 集合
  交叉乘积：(h1+l2)(h2+l1) 的电路实现 + correction 线性层吸收交叉项
  重建闭合验证：Σ kern ⊗ dir == zeroed tensor（GF(2)）
"""
from __future__ import annotations
import sys, json
import numpy as np

sys.path.insert(0, '/tmp/qc_git4/experiments/chem_refit/toolkit/compiler')

STAGES = [list(range(1, 12)), [1, 2, 4, 5, 6, 7, 8, 12, 13, 14, 15]]
S0, S1 = set(STAGES[0]), set(STAGES[1])


def zeroed_tensor(delta, brot=8, lowbits=4):
    from rank_parity import coefficients
    ac = coefficients(delta, brot, lowbits)
    A, B, O = ac.shape
    D = delta.shape[0]
    t = np.asarray(ac[1:, 1:, :], dtype=np.uint8).copy()
    for h in range(1, A):
        for l in range(1, B):
            if ((h << lowbits) | l) >= D:
                t[h - 1, l - 1, :] = 0
    return t


def kernels_from_plan(delta):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'rank_parity', '/tmp/qc_git4/experiments/chem_refit/toolkit/compiler/rank_parity.py')
    rp = importlib.util.module_from_spec(spec); spec.loader.exec_module(rp)
    ac, terms, info = rp.plan(delta, 8, 4)
    kernels = []
    for t in terms:
        for f in t['factors']:
            kernels.append({'h': f[0], 'l': f[1], 'dir': t['target_direction']})
    return kernels, ac, info


def stage_fit(l):
    """l 是 15 位 low 掩码：位 k 置 1 ⇒ low[k+1] 被用到。返回可用 stage 列表。"""
    bits = [b for b in range(15) if (l >> b) & 1]
    fits = []
    for si, stage in enumerate(STAGES):
        if all((b + 1) in set(stage) for b in bits):
            fits.append(si)
    return fits


def pair_kernels(kernels):
    """桶内配对：S0-only / S1-only / both；both 均衡分配使桶内偶数。"""
    b0, b1, both = [], [], []
    for k in kernels:
        fits = stage_fit(k['l'])
        if len(fits) == 2:
            both.append(k)
        elif fits == [0]:
            b0.append(k)
        elif fits == [1]:
            b1.append(k)
        else:
            raise ValueError(f'kernel 无法放入任何 stage: l={k["l"]}')
    # both 分配：优先补奇数桶，再均衡
    need0 = len(b0) % 2
    take0 = 0
    for i, k in enumerate(both):
        if need0 and i % 2 == 0:
            take0 += 1
    # 简单均衡：轮流分
    for i, k in enumerate(both):
        if i % 2 == 0:
            b0.append(k)
        else:
            b1.append(k)
    return b0, b1


def make_terms(bucket, stage_idx):
    """桶内两两配对 → term list（与 build_overlap 的 stage_terms 同构）。"""
    terms = []
    for i in range(0, len(bucket) - 1, 2):
        a, b = bucket[i], bucket[i + 1]
        terms.append({
            'target_direction': a['dir'] | b['dir'],
            'factors': [[a['h'], a['l']], [b['h'], b['l']]],
        })
    if len(bucket) % 2:
        # 孤尾 kernel：单 factor term（build_overlap 也支持奇数）
        a = bucket[-1]
        terms.append({'target_direction': a['dir'], 'factors': [[a['h'], a['l']]]})
    return terms


def verify_reconstruction(terms_list, tensor):
    """GF(2) 重建验证：Σ kern ⊗ dir == zeroed tensor。"""
    H, L, O = tensor.shape
    recon = np.zeros((H, L, O), dtype=np.uint8)
    for si, terms in enumerate(terms_list):
        indices = STAGES[si]
        for t in terms:
            fs = t['factors']
            kern = np.zeros((H, L), dtype=np.uint8)
            for (h, l) in fs:
                hv = np.array([(h >> b) & 1 for b in range(H)], dtype=np.uint8)
                lv = np.zeros(L, dtype=np.uint8)
                for b in range(15):
                    if (l >> b) & 1:
                        lv[b] = 1
                kern ^= np.outer(hv, lv).astype(np.uint8)
            d = t['target_direction']
            for j in range(O):
                if (d >> j) & 1:
                    recon[:, :, j] ^= kern
    return np.array_equal(recon, tensor), recon


def main():
    from borrowed_prefix import delta_batch
    z = np.load('/tmp/qc_git4/handoff/chem/refit_855x/submission.npz', allow_pickle=False)
    words = z['angle_words']
    delta = delta_batch(words, 4, 0)
    tensor = zeroed_tensor(delta)
    kernels, ac, info = kernels_from_plan(delta)
    print(f'rp.plan kernels: {len(kernels)}（paired={info["transformed_paired_products"]}）')
    b0, b1 = pair_kernels(kernels)
    print(f'桶: S0 {len(b0)} kernels, S1 {len(b1)} kernels')
    t0 = make_terms(b0, 0)
    t1 = make_terms(b1, 1)
    n_prod = sum((len(t['factors']) + 1) // 2 for t in t0 + t1)
    print(f'stage terms: S0 {len(t0)} 项, S1 {len(t1)} 项 ⇒ 乘积总数 {n_prod}')
    print(f'  对照: rp.plan 单级 224, 8.55x 两级 185')
    ok, _ = verify_reconstruction([t0, t1], tensor)
    print('GF(2) 重建闭合:', ok)
    if ok:
        json.dump({'stage_terms': [t0, t1]},
                  open('/tmp/v3_stage_terms.json', 'w'))
        print('已写 /tmp/v3_stage_terms.json')


if __name__ == '__main__':
    main()
