"""验「分四支 + 系数随支号仿射」这个假设。

先把 [1,2) 切四段，各拟合 5 阶，看四套系数能不能用 c_i(j) = a_i + b_i*j 近似。
"""
import numpy as np
from numpy.polynomial import chebyshev as C
TOL = 2.0**-24

def fit(lo, hi, d):
    tk = np.cos(np.pi*(np.arange(d+1)+0.5)/(d+1))
    ts = (hi-lo)/2*tk + (hi+lo)/2
    coef = C.chebfit((2*ts-(hi+lo))/(hi-lo), 1/np.sqrt(ts), d)
    return coef

def err(coef, lo, hi, d):
    t = np.linspace(lo, hi, 2001)
    return np.max(np.abs(C.chebval((2*t-(hi+lo))/(hi-lo), coef) - 1/np.sqrt(t)))

edges = [1.0, 1.25, 1.5, 1.75, 2.0]
coefs = [fit(edges[i], edges[i+1], 5) for i in range(4)]
print('四支各自的 5 阶误差:', [f'{err(coefs[i], edges[i], edges[i+1], 5):.2e}' for i in range(4)])

M = np.array(coefs)              # 4 × 6
j = np.arange(4)
# 仿射拟合：M[j][i] ≈ a_i + b_i j
A = np.vstack([np.ones(4), j]).T
ab, *_ = np.linalg.lstsq(A, M, rcond=None)
pred = A @ ab
worst = 0.0
for i in range(4):
    e = err(pred[i], edges[i], edges[i+1], 5)
    worst = max(worst, e)
print(f'仿射近似后的最差误差: {worst:.2e}   容差 {TOL:.2e}   {"可用" if worst < TOL else "不够"}')
print('系数偏差最大值:', f'{np.max(np.abs(pred-M)):.2e}')
