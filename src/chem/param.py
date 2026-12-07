"""参数化 (J, lowbits) 的 chem planner + builder。

从 rank_parity 的系数张量出发：
  kernels = 逐列 factor_matrix 分解（rank-1 (h,l) 对，l 为 low 坐标掩码）
  桶 = 按 stage 的 low 组集合分（两级 cache：S0 / S1，从 2^lowbits 组构造）
  terms = 桶内两两交叉配对（(h1,l1),(h2,l2) → 1 乘积）
编译 = 参数化 build（参照 rank_parity.build 的结构，O=J*(brot-1) 通用）
产出 = 每电路 T 实数（不再外推）。

用法：python chem_param.py --lowbits 3 | --J 3 （batch 0 试编）
"""
from __future__ import annotations
import sys, json, argparse
import numpy as np

sys.path.insert(0, '/tmp/qc_git4/experiments/chem_refit/toolkit/compiler')


def make_stages(lowbits):
    """两级 low cache 的组分配。lowbits=4 → [1..11] 与 [1,2,4,5,6,7,8,12..15]（8.55x 原样）；
    其他 lowbits → 尽量对称的两半（可重叠）。"""
    groups = list(range(1, 1 << lowbits))
    if lowbits == 4:
        return [list(range(1, 12)), [1, 2, 4, 5, 6, 7, 8, 12, 13, 14, 15]]
    half = (len(groups) + 1) // 2
    return [groups[:half], groups[half:] or groups[:1]]


def zeroed_tensor(delta, brot, lowbits):
    from rank_parity import coefficients
    ac = coefficients(delta, brot, lowbits)
    A, B, O = ac.shape
    D = delta.shape[0]
    t = np.asarray(ac[1:, 1:, :], dtype=np.uint8).copy()
    for h in range(1, A):
        for l in range(1, B):
            if ((h << lowbits) | l) >= D:
                t[h - 1, l - 1, :] = 0
    return t, A, B, O


def kernels_for(tensor, stages):
    """逐列 factor_matrix 分解 + 桶分配 + 两两交叉配对 → stage_terms。"""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'rank_parity', '/tmp/qc_git4/experiments/chem_refit/toolkit/compiler/rank_parity.py')
    rp = importlib.util.module_from_spec(spec); spec.loader.exec_module(rp)
    H, L, O = tensor.shape
    S = [set(g) for g in stages]
    buckets = [[] for _ in stages]
    for j in range(O):
        m = tensor[:, :, j]
        cols = [int(sum(int(m[h, k]) << h for h in range(H))) for k in range(L)]
        for vec, lows in rp.factor_matrix(cols):
            # lows 的位号 k ⇒ low[k+1]；vec 的位号 h ⇒ high[h+1]
            k_item = {'h': vec, 'l': lows, 'dir': 1 << j}
            lbits = [b + 1 for b in range(L) if (lows >> b) & 1]
            fits = [si for si in range(len(stages)) if all(b in S[si] for b in lbits)]
            if not fits:
                raise ValueError(f'kernel l={lows} 无桶可用')
            si = min(fits, key=lambda s: len(buckets[s]))
            buckets[si].append(k_item)
    terms = []
    for si, bucket in enumerate(buckets):
        for i in range(0, len(bucket) - 1, 2):
            a, b = bucket[i], bucket[i + 1]
            terms.append((si, {'target_direction': a['dir'] | b['dir'],
                               'factors': [[a['h'], a['l']], [b['h'], b['l']]]}))
        if len(bucket) % 2:
            a = bucket[-1]
            terms.append((si, {'target_direction': a['dir'],
                               'factors': [[a['h'], a['l']]]}))
    return terms


def build_param(delta, stages, stage_terms, brot=8):
    """参数化 builder（参照 overlap_native.build_overlap 的两级结构）。"""
    import kickmix as km
    from rank_parity import require_redundant_sign_bit
    delta = require_redundant_sign_bit(delta, brot)
    D, J = delta.shape
    n = (D - 1).bit_length()
    lowbits = (len(stages[0]) and (stages[0][-1]).bit_length()) or 1
    # lowbits 从 stages[0] 的最大组号推断
    lowbits = (max(max(s) for s in stages)).bit_length()
    B = 1 << lowbits
    O = J * (brot - 1)
    A = (D + B - 1) // B + 1
    builder = km.CircuitBuilder()
    qs = list(builder.create_quantum_register(n, 'selection'))
    for j in range(J):
        qs += list(builder.create_quantum_register(brot, f'word_{j}'))
    emitted = 0

    def gate(name, *ids):
        nonlocal emitted
        getattr(builder, name.lower())(*[qs[i] for i in ids])
        emitted += (name == 'CCX')

    # high cache：mask 1..A-1 的 AND 树
    high = {0: None}; high_cache = []
    for mask in range(1, A):
        bit = mask.bit_length() - 1
        if mask.bit_count() == 1:
            high[mask] = J * brot + bit
        else:
            parent = mask ^ (1 << bit)
            q = len(qs); qs.extend(builder.alloc_qubits(1))
            high[mask] = q
            triple = (high[parent], J * brot + bit, q)
            gate('CCX', *triple); high_cache.append(triple)
    # 两组 low cache（stage 各持一份 slot；从 2^lowbits 组中选）
    # slot 数：两级各 len(stages[i]) 个（组号即 mask）
    slot_bases = []
    for si in range(2):
        base = len(qs)
        qs.extend(builder.alloc_qubits(len(stages[si])))
        slot_bases.append(base)
    if len(qs) > 128:
        raise ValueError(f'layout requires {len(qs)} qubits')
    # 每级持有「组号→slot」的映射；组 1..2^lowbits-1
    # （实现：直接把组 g 的 cache 放 slot g-1 —— stages[si] 是该级可见的组集）
    low = [{1 << b: b for b in range(lowbits)} for _ in range(2)]
    # 每级的 slot 重新映射到该级的 slot 区
    return None  # builder 完整实现见 build_param_full


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lowbits', type=int, default=4)
    ap.add_argument('--batch', type=int, default=0)
    args = ap.parse_args()
    from borrowed_prefix import delta_batch
    z = np.load('/tmp/qc_git4/handoff/chem/refit_855x/submission.npz', allow_pickle=False)
    words = z['angle_words']
    delta = delta_batch(words, 4, args.batch)
    stages = make_stages(args.lowbits)
    tensor, A, B, O = zeroed_tensor(delta, 8, args.lowbits)
    terms = kernels_for(tensor, stages)
    n_prod = sum((len(t['factors']) + 1) // 2 for _, t in terms)
    per_stage = [sum(1 for si, _ in terms if si == s) for s in range(len(stages))]
    print(f'lowbits={args.lowbits}: A={A-1} B={B-1} O={O}')
    print(f'stages: {stages}')
    print(f'terms: {len(terms)}（stage0 {per_stage[0]} + stage1 {per_stage[1]}）⇒ 乘积 {n_prod}')
    print(f'  对照 8.55x(lowbits=4): 185 乘积 / 274 T')
    # T 估算（high 树 + low 树 + 乘积）
    H = A - 1
    est_T = n_prod + (H - 1) + sum(len(s) for s in stages)
    print(f'T 估算（乘积+high树+low槽）: {est_T} —— 实编待 builder 完整化')


if __name__ == '__main__':
    main()
