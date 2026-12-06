"""Almost Inverse（AIA）：多项式求逆 mod f，系数在 GF(2^12)（用 0x1009）。

与 aia_classic.poly_inv_eea 对拍。同时统计「条件操作数」——这是可逆电路的代价来源。
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/d14')
from aia_classic import (gf_mul, gf_inv, poly_strip, poly_divmod, poly_mul,
                         poly_sub, poly_is_inv, poly_inv_eea)
import numpy as np


def poly_deg(p):
    return len(p) - 1


def aia(a, f):
    """Almost Inverse：返回 (psi, stats)。

    维持 b·a ≡ c·f + u (mod x^k) 这类不变量；只用移位和加。
    """
    u = poly_strip(a[:])
    v = poly_strip(f[:])
    b = [1]
    c = [0]
    shifts = 0
    adds = 0
    iters = 0
    while poly_deg(u) > 0:
        iters += 1
        if iters > 4 * len(f):
            raise RuntimeError('too many iters')
        # while u even
        while u and u[0] == 0:
            u = poly_strip(u[1:])       # u >>= 1   （移位）
            c = [0] + c                 # c <<= 1
            shifts += 1
            if shifts > 4 * len(f):
                raise RuntimeError('too many shifts')
        if poly_deg(u) < poly_deg(v):
            u, v = v, u
            b, c = c, b
        u = poly_sub(u, v)              # u -= v    （加 = XOR）
        b = poly_sub(b, c)
        adds += 1
    # 现在 deg(u) <= 0，u = [g]；psi = b/g
    if not u or u[0] == 0:
        raise ValueError('not invertible')
    gi = gf_inv(u[0])
    psi = [gf_mul(x, gi) for x in b]
    return psi, {'iters': iters, 'shifts': shifts, 'adds': adds}


if __name__ == '__main__':
    rng = np.random.default_rng(0)
    deg_f = 35
    f = [int(rng.integers(0, 1 << 12)) for _ in range(deg_f)] + [1]
    ok = 0
    tot = 0
    st = []
    for _ in range(20):
        a = poly_strip([int(rng.integers(0, 1 << 12)) for _ in range(deg_f)])
        if not a:
            continue
        tot += 1
        try:
            psi_eea = poly_inv_eea(a, f)
            psi_aia, s = aia(a, f)
            same = (poly_divmod(poly_sub(poly_mul(psi_aia, a), poly_mul(psi_eea, a)), f)[1] == [])
            good = poly_is_inv(psi_aia, a, f)
            if good:
                ok += 1
                st.append(s)
        except Exception as e:
            print(f'  异常: {str(e)[:50]}')
    print(f'AIA：{ok}/{tot} 通过验证')
    if st:
        import statistics as S
        print(f'  迭代 中位 {S.median(x["iters"] for x in st):.0f}  最大 {max(x["iters"] for x in st)}')
        print(f'  移位 中位 {S.median(x["shifts"] for x in st):.0f}  最大 {max(x["shifts"] for x in st)}')
        print(f'  加法 中位 {S.median(x["adds"] for x in st):.0f}  最大 {max(x["adds"] for x in st)}')
        print(f'  ⇒ 上界 2·deg(f) = {2*deg_f}')
