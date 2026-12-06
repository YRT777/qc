"""loader 的乘积基分析：40 个输出位（5 列 × 8 位）的 ANF 单项式统计。

用途：判断 292 个 CCX 有没有余量。
模型：ANF 里每个 d 次单项式需要 d-1 个 CCX 搭出来（成对乘积可共享）。
"""
import numpy as np
import itertools, collections

z = np.load('/Users/yurentao/Documents/分析/kaggle/QC/submissions/v29/dfthcsos/submission.npz',
            allow_pickle=True)
W = z['angle_words']            # (1220, 75)
N, COLS = W.shape
NA = 11                         # 地址位（1220 < 2048）
assert N <= (1 << NA)

def anf(f, n=NA):
    """f: 长度 2^n 的 0/1 数组 → ANF 系数（Möbius 变换）。"""
    a = np.array(f, dtype=np.uint8, copy=True)
    for i in range(n):
        step = 1 << i
        for s in range(0, 1 << n, step * 2):
            a[s + step:s + 2 * step] ^= a[s:s + step]
    return a

def count_monomials(coeffs):
    """返回 {次数: 单项式数}"""
    d = collections.Counter()
    for m, c in enumerate(coeffs):
        if c:
            d[bin(m).count('1')] += 1
    return d

print(f'words: {N} 地址 × {COLS} 列 × 8 位')
print(f'地址位 n={NA}，表长 {1<<NA}，其中约束 {N} 个（don\'t-care {1<<NA}-{N} 个）\n')

for loader in range(3):
    cols = range(5 * loader, 5 * loader + 5)
    tot = collections.Counter()
    per = []
    for c in cols:
        v = W[:, c]
        for b in range(8):
            f = np.zeros(1 << NA, dtype=np.uint8)
            f[:N] = (v >> b) & 1
            coeffs = anf(f)
            d = count_monomials(coeffs)
            tot.update(d)
            per.append(d)
    # 每个 d 次单项式要 d-1 个 CCX
    ccx = sum((deg - 1) * n for deg, n in tot.items() if deg >= 2)
    print(f'=== loader {loader}（列 {cols.start}–{cols.stop-1}）===')
    print(f'  单项式分布: {dict(sorted(tot.items()))}')
    print(f'  ⇒ 若按「每个 d 次单项式要 d-1 个 CCX」估算: {ccx} 个 CCX')
    # 其中二次项可直接共享
    print(f'  二次项: {tot.get(2,0)} 个（可共享成对乘积）；三次及以上: '
          f'{sum(n for d,n in tot.items() if d>=3)} 个')
    print()
