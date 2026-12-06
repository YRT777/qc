"""loader 的 SOP 立方覆盖（快版）：子立方求和 DP + 贪心。

编码：每个地址位三态 {0=该位固定 0, 1=固定 1, 2=don't care}，索引 = Σ digit_b * 3^b。
DP：cube(care, val) 的计数 = 两个子立方之和（当某位是 don't care 时）。
"""
import numpy as np
import time

z = np.load('/Users/yurentao/Documents/分析/kaggle/QC/submissions/v29/dfthcsos/submission.npz',
            allow_pickle=True)
W = z['angle_words']
N = W.shape[0]
NA = 11
NT = 1 << NA
P3 = [3 ** b for b in range(NA)]
SIZE = 3 ** NA


def subcube_counts(f):
    """f: 长度 NT 的 0/1 数组。返回长度 SIZE 的计数数组（每个立方的 1 的个数）。"""
    cnt = np.zeros(SIZE, dtype=np.int32)
    # 全固定（care = all bits）的立方就是单点
    for p in range(NT):
        idx = 0
        for b in range(NA):
            idx += ((1 if (p >> b) & 1 else 0) * P3[b])
        cnt[idx] = int(f[p])
    # 按「don't care 位的数量」从少到多展开
    for b in range(NA):
        # 把所有当前 digit==2 的项，替换成两个子项之和
        # 简化：对每个 b，遍历所有 3^b 前缀组合（这里直接全表扫，靠 numpy 分块）
        step = P3[b]
        for base in range(0, SIZE, step * 3):
            for off in range(step):
                for hi in range(1, SIZE // (step * 3)):
                    pass
        # 直接暴力（NA=11, SIZE=177k，可接受）
        for idx in range(SIZE):
            if (idx // P3[b]) % 3 == 2:
                cnt[idx] = cnt[idx - P3[b]] + cnt[idx - 2 * P3[b]]
    return cnt


def cover_terms(on, off, max_terms=200):
    con = subcube_counts(on)
    coff = subcube_counts(off)
    # 候选：合法（off 计数 0）且 on 计数 > 0 的立方
    valid = np.where((coff == 0) & (con > 0))[0]
    order = valid[np.argsort(-con[valid])]
    rem = int(np.sum(on.astype(np.int64) << np.arange(NT, dtype=np.int64))) if False else None
    covered = 0
    terms = 0
    for idx in order:
        if terms >= max_terms:
            break
        care = 0; val = 0
        c = idx
        for b in range(NA):
            d = (c // P3[b]) % 3
            if d == 0: care |= (1 << b)
            elif d == 1: care |= (1 << b); val |= (1 << b)
        pts = [val]
        for b in range(NA):
            if not (care >> b) & 1:
                pts = [p for p in pts for p in (p, p | (1 << b))]
        pts = [p for p in pts if p < NT and on[p]]
        add = sum(1 for p in pts if not (covered >> p) & 1)
        if add == 0:
            continue
        for p in pts:
            covered |= (1 << p)
        terms += 1
    return terms


for c in (0, 1):
    for b in (0, 7):
        v = (W[:, c] >> b) & 1
        on = np.zeros(NT, dtype=np.int8); on[:N] = v
        off = np.zeros(NT, dtype=np.int8); off[:N] = 1 - v
        t0 = time.time()
        t = cover_terms(on, off)
        print(f'  col{c} bit{b}: ON={int(on.sum())} ⇒ 立方项数 {t}（{time.time()-t0:.1f}s）', flush=True)
