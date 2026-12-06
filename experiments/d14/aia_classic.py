"""Almost Inverse：多项式求逆 mod σ（系数在 GF(2^12)）。纯古典验证。"""
import numpy as np

N = 12
POLY = 0b1000000001001        # 0x1009 = x^12+x^3+1（真不可约，已验 4095/4095）

def gf_mul(a, b):
    r = 0
    for i in range(N):
        if (b >> i) & 1:
            r ^= a << i
    for k in range(2*N-2, N-1, -1):
        if (r >> k) & 1:
            r ^= POLY << (k - N)
    return r & ((1 << N) - 1)

def gf_inv(a):
    if a == 0: raise ZeroDivisionError
    for b in range(1, 1 << N):
        if gf_mul(a, b) == 1: return b
    raise ValueError

def poly_strip(p):
    while p and p[-1] == 0: p = p[:-1]
    return p

def poly_inv_eea(a, f):
    """参考实现：扩展欧几里得求 a^-1 mod f（多项式，系数为 GF(2^12)）。

    两组系数：u 陪 f，v 陪 a。不变量 u_i*f + v_i*a = r_i。
    """
    r0, r1 = poly_strip(f[:]), poly_strip(a[:])
    u0, u1 = [1], [0]
    v0, v1 = [0], [1]
    while r1:
        q, r = poly_divmod(r0, r1)
        r0, r1 = r1, r
        u0, u1 = u1, poly_sub(u0, poly_mul(q, u1))
        v0, v1 = v1, poly_sub(v0, poly_mul(q, v1))
    g = r0[0] if r0 else 0
    if g == 0: raise ValueError('not invertible')
    gi = gf_inv(g)
    # 不变式：v0*a ≡ r0 mod f，末态 r0 = gcd ⇒ psi = v0/gcd
    return [gf_mul(c, gi) for c in v0]

def poly_divmod(a, b):
    a = poly_strip(a[:]); b = poly_strip(b[:])
    if not b: raise ZeroDivisionError('divide by zero poly')
    q = [0]*max(1, len(a)-len(b)+1)
    binv = gf_inv(b[-1])
    while len(a) >= len(b) and any(a):
        d = len(a) - len(b)
        c = gf_mul(a[-1], binv)
        q[d] ^= c
        for i in range(len(b)):
            a[i+d] ^= gf_mul(c, b[i])
        a = poly_strip(a)
    return poly_strip(q), poly_strip(a)

def poly_mul(a, b):
    if not a or not b: return []
    r = [0]*(len(a)+len(b)-1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                if y: r[i+j] ^= gf_mul(x, y)
    return poly_strip(r)

def poly_sub(a, b):
    n = max(len(a), len(b))
    r = [0]*n
    for i in range(n):
        r[i] = (a[i] if i < len(a) else 0) ^ (b[i] if i < len(b) else 0)
    return poly_strip(r)

def poly_is_inv(psi, a, f):
    """验证 psi·a ≡ 1 mod f"""
    prod = poly_mul(psi, a)
    _, r = poly_divmod(prod, f)
    return len(r) == 1 and r[0] == 1

if __name__ == '__main__':
    rng = np.random.default_rng(0)
    deg_f = 35
    f = [int(rng.integers(0, 1 << N)) for _ in range(deg_f)] + [1]   # 首一
    ok = 0; tot = 0
    for _ in range(20):
        a = [int(rng.integers(0, 1 << N)) for _ in range(deg_f)]
        a = poly_strip(a)
        if not a: continue
        tot += 1
        try:
            psi = poly_inv_eea(a, f)
            if poly_is_inv(psi, a, f): ok += 1
        except Exception:
            pass
    print(f'EEA 参考实现：{ok}/{tot} 通过验证')
