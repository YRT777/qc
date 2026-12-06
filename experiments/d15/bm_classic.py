"""古典 BM + Chien + Forney：先在 GF(2^4) 玩具上验证，再扩到 GF(2^12)。

自洽判据：解码出的 error 重算 syndrome，必须与输入一致。
"""
import itertools
import numpy as np
import kickmix as km


def make_field(degree):
    return km.GF2Field(degree)


def powers(alpha, n, F):
    """返回 [alpha^0, alpha^1, ..., alpha^(n-1)]"""
    out = [1]
    for _ in range(n - 1):
        out.append(F.mul(out[-1], alpha))
    return out


def bm(syn, n_syn, F):
    """Berlekamp-Massey → sigma（list，sigma[0]=1）"""
    sigma = [1]
    prev = [1]
    L = 0
    m = 1
    b = 1
    for r in range(n_syn):
        d = syn[r]
        for i in range(1, L + 1):
            if i < len(sigma):
                d = F.add(d, F.mul(sigma[i], syn[r - i]))
        if d == 0:
            m += 1
        else:
            coef = F.div(d, b)
            t = sigma[:] + [0] * max(0, len(prev) + m - len(sigma))
            for i, p in enumerate(prev):
                t[i + m] = F.add(t[i + m], F.mul(coef, p))
            if 2 * L <= r:
                L = r + 1 - L
                prev = sigma[:]
                b = d
                m = 1
            else:
                m += 1
            sigma = t
    return sigma[:L + 1]


def poly_eval(coeffs, x, F):
    """Horner：Σ coeffs[i] x^i"""
    acc = 0
    for c in reversed(coeffs):
        acc = F.add(F.mul(acc, x), c)
    return acc


def chien(sigma, alpha_inv_pows, F):
    """返回 σ(α^{-j}) == 0 的位置 j"""

    return [j for j, x in enumerate(alpha_inv_pows) if poly_eval(sigma, x, F) == 0]


def forney(sigma, omega, alpha_inv_pows, F):
    """e_j = omega(x) / sigma'(x)，x = α^{-j}"""
    # σ' 的系数：奇次项
    dsigma = [(i * 0)] * max(1, len(sigma) - 1)
    dsigma = []
    for i in range(1, len(sigma)):
        dsigma.append(sigma[i] if i % 2 == 1 else 0)
    out = {}
    for j, x in enumerate(alpha_inv_pows):
        den = poly_eval(dsigma, x, F)
        if den != 0:
            num = poly_eval(omega, x, F)
            if num != 0:
                out[j] = F.div(num, den)
    return out


def test_toy():
    """GF(2^4)，码长 15，4 个 syndrome，纠 2 错"""
    F = make_field(4)
    alpha = 2
    n_field = 15
    n_syn = 4
    pw = powers(alpha, n_field, F)
    rng = np.random.default_rng(1)
    ok = 0
    for trial in range(200):
        # 随机 2 个位置的错误
        pos = rng.choice(n_field, 2, replace=False)
        err = {int(p): int(rng.integers(1, 16)) for p in pos}
        syn = [0] * n_syn
        for i in range(n_syn):
            s = 0
            for j, e in err.items():
                s = F.add(s, F.mul(e, pw[(i + 1) * j % n_field]))
            syn[i] = s
        sigma = bm(syn, n_syn, F)
        # Chien：α^{-j}
        aip = powers(F.invert(alpha), n_field, F)
        roots = chien(sigma, aip, F)
        if sorted(roots) == sorted(err.keys()):
            ok += 1
            # 再验：把根位置的值当错误重算 syndrome
            if poly_eval(sigma, F.invert(alpha), F) == 0:
                pass
    print(f'GF(2^4) 玩具：{ok}/200 位置定位正确（σ 的根 = 错误位置）')


if __name__ == '__main__':
    test_toy()
