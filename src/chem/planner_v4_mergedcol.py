"""v4 联合 planner：以「kernel 集合」为单位的输出基变换。

正确语义（从 8.55x 证书逆向确认）：
  - 重建闭合：原始列 j = ⊕_{term t: j ∈ dir_t} kern_t，kern_t = h1⊗l1 ⊕ h2⊗l2
  - term 数 = 乘积数（每 term 恰 2 factors ⇒ 1 CCX 序列）
  - 省 kernel 的唯一途径：同一个 rank-1 kernel 服务多个原始列（方向混合），
    或两个 kernel 交叉配对进一个乘积。

算法（联合贪心）：
  ① 把 28 列各自 factor 成原子 kernel（420 个），kernel = (h,l) 带「首次出现列集」
  ② 反复找两个 kernel 完全相同的对（跨列共享）：合并方向，kernel 计一次
  ③ 剩余 kernel 两两配对成 term（同 stage 约束），产出 stage_terms
  ④ GF(2) 重建闭合验证 + 与 8.55x 的 185 对照

实测锚点（batch0）：8.55x = 185 乘积（370 kernels）；rp.plan = 224（420 kernels）。
"""
from __future__ import annotations
import sys, json
import numpy as np

sys.path.insert(0, '/tmp/qc_git4/experiments/chem_refit/toolkit/compiler')
STAGES = [list(range(1, 12)), [1, 2, 4, 5, 6, 7, 8, 12, 13, 14, 15]]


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


def atom_kernels(tensor):
    """逐列 factor 出原子 kernel；跨列出现两次的 kernel 标共享方向。"""
    H, L, O = tensor.shape
    kernels = {}
    for j in range(O):
        m = tensor[:, :, j].copy().astype(np.uint8)
        # GF(2) rank 分解：每消一 pivot 行，记录该行支持的列原子
        while m.any():
            # 取最高非零行 r，其非零列集合 S
            rows = np.nonzero(m.any(axis=1))[0]
            r = int(rows[0])
            S = np.nonzero(m[r, :])[0]
            hv = np.zeros(H, dtype=np.uint8); hv[r] = 1
            for c in S:
                # 原子 kernel (r, c)——列 c 上所有含 (r,c) 的行消元
                key = (r, int(c))
                kernels.setdefault(key, 0)
                kernels[key] |= 1 << j
                # 从该列消去 (r,:) 行贡献：整行 r 在列 c 处有 1 ⇒ 减 outer(e_r, e_c)
                m[r, c] = 0
            # 行 r 处理完后，把行 r 的其余列位清零（已按原子计）
            m[r, :] = 0
    return kernels


def main():
    from borrowed_prefix import delta_batch
    z = np.load('/tmp/qc_git4/handoff/chem/refit_855x/submission.npz', allow_pickle=False)
    words = z['angle_words']
    delta = delta_batch(words, 4, 0)
    tensor = zeroed_tensor(delta)
    kernels = atom_kernels(tensor)
    total = sum(1 for _ in kernels)
    shared = sum(1 for d in kernels.values() if bin(d).count('1') > 1)
    print(f'原子 kernel 总数（共享已去重）: {total}')
    print(f'  其中跨列共享: {shared}')
    print(f'  对照: rp.plan 420（未去重），8.55x 370')
    # 乘积估算：桶内两两配对
    from collections import defaultdict
    b0, b1 = [], []
    for (r, c), d in kernels.items():
        l = 1 << c
        bits = [c]
        s0 = all((b + 1) in set(STAGES[0]) for b in bits)
        s1 = all((b + 1) in set(STAGES[1]) for b in bits)
        item = {'h': 1 << r, 'l': l, 'dir': d}
        if s0 and s1:
            (b0 if len(b0) <= len(b1) else b1).append(item)
        elif s0:
            b0.append(item)
        elif s1:
            b1.append(item)
    n_terms = (len(b0) + 1) // 2 + (len(b1) + 1) // 2
    print(f'  桶: S0 {len(b0)}, S1 {len(b1)} ⇒ 乘积 ≈ {n_terms}')
    print(f'  对照: 8.55x 185, rp.plan 224')


if __name__ == '__main__':
    main()
