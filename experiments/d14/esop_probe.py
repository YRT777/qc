"""loader 的 SOP 立方覆盖：位集实现，测一个输出位的项数（判断量级）。

思路：2048 个地址 → 2048-bit 整数。立方 = (care_mask, value) 对应的点集位掩码。
有效立方 = 与 OFF 集无交集。贪心选覆盖 ON 最多的。
"""
import numpy as np
import time

z = np.load('/Users/yurentao/Documents/分析/kaggle/QC/submissions/v29/dfthcsos/submission.npz',
            allow_pickle=True)
W = z['angle_words']
N = W.shape[0]
NA = 11
NT = 1 << NA

# 预计算每个地址的位模式
ADDR = np.arange(NT, dtype=np.uint64)


def point_bits(care_mask, value):
    """care_mask 里为 1 的位固定成 value；返回 2048-bit 整数"""
    mask = np.ones(NT, dtype=bool)
    for b in range(NA):
        if (care_mask >> b) & 1:
            mask &= ((ADDR >> b) & 1) == ((value >> b) & 1)
    v = 0
    for p in np.where(mask)[0]:
        v |= (1 << int(p))
    return v, int(mask.sum())


def greedy_cover(on_set, off_set, max_terms=400):
    """on_set/off_set 都是 2048-bit 整数"""
    rem = on_set
    terms = 0
    while rem and terms < max_terms:
        best_cov = 0
        best_cube = None
        # 枚举所有立方：3^11 = 177147（每个 bit 三态）
        # 用递归生成，剪枝：只考虑「包含 rem 里最低位」的立方
        low = (rem & -rem).bit_length() - 1
        for code in range(3 ** NA):
            care = 0
            val = 0
            c = code
            ok = True
            for b in range(NA):
                d = c % 3
                c //= 3
                if d == 1:
                    care |= (1 << b); val |= ((low >> b) & 1) << b
                elif d == 2:
                    care |= (1 << b); val |= (1 - ((low >> b) & 1)) << b
            # 立方位集
            m = 0
            pts = [val]
            free = [b for b in range(NA) if not (care >> b) & 1]
            for b in free:
                pts = [p for p in pts for p in (p, p | (1 << b))]
            for p in pts:
                m |= (1 << p)
            if m & off_set:
                continue
            cov = bin(m & rem).count('1')
            if cov > best_cov:
                best_cov, best_cube = cov, m
        if not best_cube:
            break
        rem &= ~best_cube
        terms += 1
    return terms


for loader in [0]:
    for c in [0, 1]:
        for b in [0, 3, 7]:
            v = (W[:, c] >> b) & 1
            on = 0
            off = 0
            for p in range(NT):
                if p < N:
                    if v[p]:
                        on |= (1 << p)
                    else:
                        off |= (1 << p)
            t0 = time.time()
            terms = greedy_cover(on, off, max_terms=120)
            print(f'  loader{loader} col{c} bit{b}: ON={bin(on).count("1")} '
                  f'⇒ 立方项数 {terms}（{time.time()-t0:.1f}s）')
