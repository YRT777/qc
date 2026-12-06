"""数「多项式求根」的域乘次数（小实例实测），对比 Chien 搜索。

严格性：每个多项式运算都用 kickmix 的 GF2Field 精确算，乘法单独计数。
"""
import itertools
import numpy as np
import kickmix as km


class Counter:
    def __init__(self, F):
        self.F = F
        self.mul = 0
        self.add = 0

    def M(self, a, b):
        self.mul += 1
        return self.F.mul(a, b)

    def A(self, a, b):
        self.add += 1
        return self.F.add(a, b)


def poly_mul(C, a, b):
    if not a or not b:
        return []
    r = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                if y:
                    r[i + j] = C.A(r[i + j], C.M(x, y))
    return strip(r)


def strip(p):
    while p and p[-1] == 0:
        p = p[:-1]
    return p


def poly_divmod(C, a, b):
    a = strip(a[:]); b = strip(b[:])
    if not b:
        raise ZeroDivisionError
    q = [0] * max(1, len(a) - len(b) + 1)
    binv = C.F.invert(b[-1])
    C.mul += 1
    while len(a) >= len(b):
        d = len(a) - len(b)
        c = a[-1]
        q[d] = c
        for i in range(len(b)):
            a[i + d] = C.A(a[i + d], C.M(c, b[i]))
        a = strip(a)
        if not a:
            break
    return strip(q), a


def poly_gcd(C, a, b):
    a, b = strip(a[:]), strip(b[:])
    while b:
        _, r = poly_divmod(C, a, b)
        a, b = b, r
    # 归一化（除以首项系数）—— 计 1 次乘
    if a:
        li = C.F.invert(a[-1]); C.mul += 1
        a = [C.M(c, li) for c in a]
    return a


def poly_mod(C, a, m):
    return poly_divmod(C, a, m)[1]


def poly_pow_mod(C, base, e, m):
    """快速幂 mod m，逐位平方"""
    res = [1]
    b = strip(base[:])
    while e:
        if e & 1:
            res = poly_mod(C, poly_mul(C, res, b), m)
        b = poly_mod(C, poly_mul(C, b, b), m)
        e >>= 1
    return res


def evalp(C, p, x):
    acc = 0
    for c in reversed(p):
        acc = C.A(C.M(acc, x), c)
    return acc


def find_roots(C, sigma, q, rng):
    """Cantor–Zassenhaus 风格：用 trace 分裂，返回根集合"""
    sigma = strip(sigma[:])
    d = len(sigma) - 1
    if d <= 0:
        return []
    if d == 1:
        # 单根：x = -a0/a1
        li = C.F.invert(sigma[1]); C.mul += 1
        return [C.M(sigma[0], li)]
    if d == 2:
        # 二次：用求根公式（特征 2：x^2 + bx + c，令 y = x/b，解 y^2+y = c/b^2）
        b = sigma[1] / sigma[0] if False else None
        # 用暴力兜底（小域）
        roots = [x for x in range(q) if evalp(C, sigma, x) == 0]
        return roots
    # 大次数：trace 分裂
    for attempt in range(20):
        a = int(rng.integers(1, q))
        # T(x) = Σ_{i=0}^{log2 q - 1} (a x)^{2^i}  mod sigma
        lp = (q - 1).bit_length() - 1
        t = [0]
        base = [0, a]
        for _ in range(lp):
            base = poly_mod(C, poly_mul(C, base, base), sigma)
            t = [(t[i] if i < len(t) else 0) for i in range(max(len(t), len(base)))]
            for i, c in enumerate(base):
                t[i] = C.A(t[i], c)
        t = strip(t)
        g = poly_gcd(C, sigma, t)
        if 0 < len(g) - 1 < d:
            return find_roots(C, g, q, rng) + find_roots(C, poly_divmod(C, sigma, g)[0], q, rng)
    return [x for x in range(q) if evalp(C, sigma, x) == 0]


def main():
    deg = 4
    q = 1 << deg
    F = km.GF2Field(deg)
    rng = np.random.default_rng(5)

    print(f'GF(2^{deg})，q={q}')
    print(f"{'σ 次数':>6}{'求根乘法':>10}{'Chien 乘法':>12}{'比值':>8}")
    for d in (2, 3, 4):
        # 随机取 d 个不同根，构造 σ = Π(x - r)
        rs = rng.choice(q, d, replace=False).tolist()
        sigma = [1]
        for r in rs:
            sigma = poly_mul(Counter(F), sigma, [r, 1])
        C = Counter(F)
        got = sorted(find_roots(C, sigma, q, rng))
        ok = sorted(rs) == got
        chien = q * d          # 逐位置 d 次乘
        print(f'{d:>6}{C.mul:>10,}{chien:>12,}{chien/max(C.mul,1):>7.1f}×  根正确={ok}')
    print()
    print('⇒ 外推到真实规模（m=4095, deg=35）：')
    print('   Chien      : 4095 × 35 = 143,325 次乘')
    print('   求根 O(deg²): 约 35² = 1,225 次乘（× 若干轮分裂）')


if __name__ == '__main__':
    main()
