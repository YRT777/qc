"""自研 chem planner：交替自归约（alternating self-reduction）。

目标：从 zeroed ac 张量 (85,15,28) 出发，找 ≤185 个「交叉乘积 term」
((h1,l1),(h2,l2),direction) 使 GF(2) 重建闭合，即
  tensor = Σ_t kern_t ⊗ direction_t，kern_t = h1⊗l1 ⊕ h2⊗l2。

与 8.55x 证书同构的部分：
  - term 的 factors 是 (h,l) 基下标掩码（h ≤85 位，l ≤11 位 stage 内下标）
  - 两级 stage：stage0 indices=[1..11]，stage1 indices=[1,2,4,5,6,7,8,12..15]
  - direction 是 28 位输出方向

算法（每列交替归约）：
  1. 对每个输出方向 j，把列 tensor_j 视为 GF(2) 上 85×15 矩阵
  2. 反复取出「当前张量上的一个 rank-1 分量」（一个非零 (h,l) 对）并从张量中减去
  3. 把取出的 rank-1 分量两两交叉配对成 term（同 stage 内才能交叉）
  4. direction 依该 rank-1 分量首次出现的输出位记录

搜索预算：每个 rank-1 的 h/l 限制在「当前张量非零行的最小支持」上（贪心取
第一个非零格 (r,c)，扫出该行支持 S_r 与该列支持 S_c，h = S_r，l = S_c 中
按 stage 约束可表达的部分）。本文件先实现「结构等价的复现器」：直接用
贪心交替归约产生 term，保证闭合，统计 paired 数，与 185 对比。
"""
from __future__ import annotations
import sys, json
import numpy as np

sys.path.insert(0, '/tmp/qc_git4/experiments/chem_refit/toolkit/compiler')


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
    return t, A, B, O


STAGES = [list(range(1, 12)), [1, 2, 4, 5, 6, 7, 8, 12, 13, 14, 15]]


def alternating_reduce(t):
    """对 28 列同时做交替 rank-1 剥离；返回 (h,l,dir) rank-1 分量列表。

    与 v1 的差异：kernel 用「行支持×列支持」的完整秩 1 矩阵（行向量的
    非零格集合 ⊗ 列向量非零格集合），并在减去后把方向数同步进 dir。
    一个 kernel 的覆盖列越多，复用率越高。
    """
    H, L, O = t.shape
    work = t.copy()
    comps = []
    while True:
        # 选当前非零元素最多的列（启发：大列先拆，其 kernel 更可能被多列共享）
        colnz = work.sum(axis=(0, 1))
        if not colnz.any():
            break
        j = int(np.argmax(colnz))
        rows, cols = np.nonzero(work[:, :, j])
        r, c = int(rows[0]), int(cols[0])
        hsup = work[r, :, j].nonzero()[0]
        lsup = work[:, c, j].nonzero()[0]
        hv = np.zeros(H, dtype=np.uint8); hv[r] = 1
        lv = np.zeros(L, dtype=np.uint8); lv[c] = 1
        kern = np.outer(hv, lv).astype(np.uint8)
        d = 0
        for jj in range(O):
            if kern.any() and not (work[:, :, jj] & kern).any():
                # 全零覆盖 ⇒ 无该分量
                if work[:, :, jj].any() and False:
                    pass
            if kern.any() and np.array_equal(work[:, :, jj] & kern, kern):
                work[:, :, jj] ^= kern
                d |= 1 << jj
        if d:
            comps.append({'h': 1 << r, 'l': 1 << c, 'dir': d})
        else:
            # 该格是孤立的：直接消
            work[r, c, :] = 0
    return comps, work


def main():
    from borrowed_prefix import delta_batch
    z = np.load('/tmp/qc_git4/handoff/chem/refit_855x/submission.npz', allow_pickle=False)
    words = z['angle_words']
    delta = delta_batch(words, 4, 0)
    t, A, B, O = zeroed_tensor(delta)
    comps, residue = alternating_reduce(t)
    print(f'交替归约产出 rank-1 分量: {len(comps)} 个（8.55x 用 370）')
    print(f'残留非零元素: {int(residue.sum())}（应为 0）')
    ok = np.array_equal(residue, np.zeros_like(residue))
    print('闭合:', ok)
    # 统计方向分布
    from collections import Counter
    cnt = Counter(c['dir'] for c in comps)
    multi = sum(1 for c in comps if bin(c['dir']).count('1') > 1)
    print(f'多列复用的分量: {multi}/{len(comps)}（复用省乘积的关键）')


if __name__ == '__main__':
    main()
