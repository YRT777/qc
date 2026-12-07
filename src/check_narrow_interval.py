"""验两件事：
1. 他的阶数表（[1,2) 8 阶、[1,1.25) 5 阶等）对不对；
2. 「迭代归一化到 [1,1.25)」这个区间到底对不对 —— while x>=1.25: x/=2 实际落在哪。
"""
import numpy as np

TOL = 2.0 ** -24


def cheb_degree(lo, hi, f, deg_max=20):
    """在 [lo,hi] 上找能让 |p-f| < TOL 的最小多项式阶。"""
    t = (2 * np.arange(4000) + 1) / 4000 * np.pi
    xs = np.cos(t) * (hi - lo) / 2 + (hi + lo) / 2
    ys = f(xs)
    for d in range(1, deg_max + 1):
        V = np.vander(xs, d + 1, increasing=True)
        c, *_ = np.linalg.lstsq(V, ys, rcond=None)
        # 稠密校验
        xx = np.linspace(lo, hi, 20001)
        err = np.max(np.abs(np.vander(xx, d + 1, increasing=True) @ c - f(xx)))
        if err < TOL:
            return d, err
    return None, None


f = lambda x: 1.0 / np.sqrt(x)

print('区间            最小阶   实测误差')
for lo, hi in ((1, 2), (1, 1.5), (1, 1.25), (1, 1.125), (0.625, 1.25), (0.5, 1.5)):
    d, e = cheb_degree(lo, hi, f)
    print('[%.4g, %.4g)  %s  %s' % (lo, hi, d, ('%.2e' % e) if e else '-'))

print()
print('迭代归一化 while x>=1.25: x/=2 的实际落点：')
for x in (1.0, 1.2, 1.24, 1.3, 1.6, 1.9, 2.0, 3.0, 0.7, 0.6):
    y = x
    k = 0
    while y >= 1.25:
        y /= 2
        k += 1
    print('  x=%.2f  shift %d 次 ⇒ %.4f' % (x, k, y))
