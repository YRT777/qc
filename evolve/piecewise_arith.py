"""受限版算术层：按指数分 8 段，每段 d 阶 Chebyshev 逼近 m^(-1/2)，乘 2^(-b/2)。

判据：x=1..255 全量相位误差 < 2^-24。
"""
import numpy as np
from numpy.polynomial import chebyshev as C

TOL = 2.0**-24
XS = np.arange(1, 256)

def fit_piece(b, d):
    lo = 1 << b
    hi = min((1 << (b + 1)) - 1, 255)
    xs = np.arange(lo, hi + 1)
    u = xs / lo - 1.0                     # m - 1 ∈ [0,1)
    y = (1.0 + u) ** -0.5                 # m^(-1/2)
    z = 2 * u - 1                         # 映射到 [-1,1] 给 Chebyshev
    coef = C.chebfit(z, y, min(d, len(xs) - 1))
    pred = C.chebval(z, coef)
    return coef, float(np.max(np.abs(pred - y)))

def evaluate(coefs, d):
    worst = 0.0
    for x in XS:
        b = int(np.floor(np.log2(x)))
        u = x / (1 << b) - 1.0
        val = C.chebval(2 * u - 1, coefs[b])          # ≈ m^(-1/2)
        got = val * 2.0 ** (-b / 2.0)                  # 乘上 2^(-b/2)
        worst = max(worst, abs(got - 1.0 / np.sqrt(x)))
    return worst

print(f'容差 {TOL:.2e}')
for d in (3, 4, 5, 6, 7, 8):
    coefs = {}
    wf = 0.0
    for b in range(8):
        c, e = fit_piece(b, d)
        coefs[b] = c
        wf = max(wf, e)
    w = evaluate(coefs, d)
    print(f'  阶数 {d}: 段内 {wf:.2e}   全量 {w:.2e}   {"过" if w < TOL else "不过"}')
