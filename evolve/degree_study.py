"""纯算术研究：把归一化区间压窄，能省多少阶？用 Chebyshev 拟合测。

目标：在归一化后的区间上，用多项式逼近 1/sqrt(t)，误差 < 2^-24。
"""
import numpy as np
from numpy.polynomial import chebyshev as C

TOL = 2.0**-24

def min_degree(lo, hi, maxd=20):
    """在 [lo,hi] 上逼近 1/sqrt(t)，返回最小阶数。"""
    t = np.linspace(lo, hi, 4001)
    y = 1.0/np.sqrt(t)
    for d in range(2, maxd+1):
        # Chebyshev 插值到 d+1 个节点
        xk = np.cos(np.pi*(np.arange(d+1)+0.5)/(d+1))
        tk = (hi-lo)/2*xk + (hi+lo)/2
        coef = C.chebfit((2*tk-(hi+lo))/(hi-lo), y_at(tk), d) if False else C.chebfit((2*tk-(hi+lo))/(hi-lo), 1/np.sqrt(tk), d)
        err = np.max(np.abs(C.chebval((2*t-(hi+lo))/(hi-lo), coef) - y))
        if err < TOL:
            return d, err
    return None, None

def y_at(t): return 1/np.sqrt(t)

if __name__ == '__main__':
    print(f'容差 {TOL:.3e}')
    for lo, hi, name in ((1.0,2.0,'[1,2)'),(1.0,1.5,'[1,1.5)'),(1.0,1.25,'[1,1.25)'),(1.0,1.125,'[1,1.125)')):
        d, e = min_degree(lo, hi)
        print(f'{name:10s} 最小阶数 {d}   误差 {e:.2e}')
