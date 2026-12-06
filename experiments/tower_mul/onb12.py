"""构造 GF(2^12) 的 Type I 正规基乘法表，数 AND 数并验真值。

算法（Mullin-Onyszchuk-Vanstone-Wilson 1988 / BG_9）：
  f(x) = x^m + x^{m-1} + ... + x + 1  (m=12, m+1=13 素数, ord_13(2)=12 ⇒ Type I)
  A[i] = x^{2^i} mod f
  T' [i] = x * x^{2^i} mod f
  T = T' · A^{-1}
  λ_{ij} = T[(j-i) mod m][(-i) mod m]
"""
import numpy as np

M = 12
F_POLY = (1 << M) - 1          # x^12+...+1 的位掩码（12 个 1）

def polymulmod(a, b, mod=F_POLY, m=M):
    """GF(2)[x] 模 mod 乘法（mod 是 12 次多项式，位 0..12）。"""
    r = 0
    while b:
        if b & 1: r ^= a
        b >>= 1
        a <<= 1
        if a >> m & 1:
            a ^= mod | (1 << m)     # 约简：mod 含 x^m 以下，加上 x^m
    return r & ((1 << m) - 1)

def mat_inv_gf2(A):
    n = len(A); M_ = [[ (A[i] >> j) & 1 for j in range(n)] + [1 if i == j else 0 for j in range(n)] for i in range(n)]
    for c in range(n):
        p = next((i for i in range(c, n) if M_[i][c]), None)
        if p is None: return None
        M_[c], M_[p] = M_[p], M_[c]
        for i in range(n):
            if i != c and M_[i][c]:
                M_[i] = [u ^ v for u, v in zip(M_[i], M_[c])]
    return [sum(M_[i][n + j] << j for j in range(n)) for i in range(n)]

def matmul_gf2(A, B):
    """行用位掩码表示：C[i] 的第 j 位 = parity(A[i] & B 的第 j 列)。"""
    n = len(A)
    Bt = [sum(((B[i] >> j) & 1) << i for i in range(n)) for j in range(n)]
    out = []
    for i in range(n):
        row = 0
        for j in range(n):
            row |= (bin(A[i] & Bt[j]).count('1') & 1) << j
        out.append(row)
    return out

# A[i] = x^{2^i} mod f
A = []
cur = 2                      # β = x
for i in range(M):
    A.append(cur)
    cur = polymulmod(cur, cur)      # 平方

# T'[i] = x * x^{2^i}
Tp = [polymulmod(A[i], 2) for i in range(M)]

Ainv = mat_inv_gf2(A)
T = matmul_gf2(Tp, Ainv)

lam = {}
for i in range(M):
    for j in range(M):
        if (T[(j - i) % M] >> ((-i) % M)) & 1:
            lam[(i, j)] = 1

print(f'非零项 {len(lam)}  期望 {2*M-1}')
print('项 (i,j):', sorted(lam)[:26])

# ---------- 验证乘法 ----------
def basis_to_poly(coords):
    """coords[i] 对应 A[i] = x^{2^i} mod f，线性组合还原成多项式。"""
    r = 0
    for i, c in enumerate(coords):
        if c: r ^= A[i]
    return r

def lam_product(a, b, shift=1):
    """按 λ 表算乘积的坐标。"""
    c = [0] * M
    for k in range(M):
        acc = 0
        for (i, j) in lam:
            acc ^= a[(i + shift * k) % M] & b[(j + shift * k) % M]
        c[k] = acc
    return c

def poly_to_coords(x):
    """把多项式表示转成 A 基坐标（解线性系统）。"""
    rows = [[(A[i] >> k) & 1 for i in range(M)] + [(x >> k) & 1] for k in range(M)]
    for col in range(M):
        p = next((r for r in range(col, M) if rows[r][col]), None)
        if p is None: return None
        rows[col], rows[p] = rows[p], rows[col]
        for r in range(M):
            if r != col and rows[r][col]:
                rows[r] = [u ^ v for u, v in zip(rows[r], rows[col])]
    return [rows[i][M] for i in range(M)]

def poly_mul(a, b):
    """直接用 kickmix 的 GF 乘法。"""
    import kickmix as km
    return km.GF2Field(12).mul(a, b)

import random
rng = random.Random(7)
for shift in (1, -1):
    ok = 0; tot = 0
    for _ in range(30):
        x = rng.randrange(1, 4096); y = rng.randrange(1, 4096)
        cx, cy = poly_to_coords(x), poly_to_coords(y)
        if cx is None or cy is None: continue
        cc = lam_product(cx, cy, shift)
        got = basis_to_poly(cc)
        tot += 1
        ok += (got == poly_mul(x, y))
    print(f'shift={shift:+d}: {ok}/{tot} 正确')
