"""数每组需要几项：按 Walsh 系数大小排序，看误差随项数的衰减。

v6 用满 15 非空项做精确插值；容差 1e-6，可能 6~8 项就够。
"""
import itertools, math
import numpy as np

MASK = (1 << 64) - 1
def target(x):
    if x == 0:
        return 0.0
    r = math.isqrt((1 << 130) // x)
    return (((r + 1) >> 1) & MASK) / 2.0**64

Ss = [S for k in range(1, 5) for S in itertools.combinations(range(4), k)]
A = np.array([[1.0] + [float(sum((y >> j) & 1 for j in S) % 2) for S in Ss] for y in range(16)])

print(f'{"项数":>4} {"最差误差":>12} {"组数超容差":>10}  {"估算 cost":>10}')
for k in range(1, 16):
    worst = 0.0; bad = 0; nterms = 0
    for r0 in range(16):
        Y = np.array([target((y << 4) | r0) for y in range(16)])
        c, *_ = np.linalg.lstsq(A, Y, rcond=None)
        order = np.argsort(-np.abs(c[1:]))
        keep = set(order[:k])
        cc = c.copy()
        cc[1:] = [c[1+i] if i in keep else 0.0 for i in range(15)]
        pred = A @ cc
        e = float(np.max(np.abs(pred - Y)))
        worst = max(worst, e)
        nterms += len([i for i in keep])
        if e > 1e-6: bad += 1
    ccx = 16 * 10 + 2 * nterms
    zp = 16 + nterms
    print(f'{k:4d} {worst:12.2e} {bad:10d}  {12*(ccx+5.3*zp):10,.0f}')
