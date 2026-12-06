"""Schur 连分数 vs Berlekamp-Massey：数「GF(2^b) 乘法次数」。

小规模验证：只数「多项式乘法/除法的次数」，不写电路。
理论：BM 3n²，Schur 2n²（mrmeows 的说法）。
如果验证成立 → 值得写电路。
"""
import random

PRIM = {4: 0b10011, 8: 0b100011101}   # GF(2^4), GF(2^8)

class GF:
    def __init__(self, b):
        self.b = b; self.prim = PRIM[b]; self.n = 1 << b
        self.exp = [0]*(2*self.n); self.log = [0]*self.n
        x = 1
        for i in range(self.n-1):
            self.exp[i] = x; self.log[x] = i
            x <<= 1
            if x & self.n: x ^= self.prim
        for i in range(self.n-1, 2*self.n):
            self.exp[i] = self.exp[i-(self.n-1)]
        self.mults = 0
    def mul(self, a, b):
        if a == 0 or b == 0: return 0
        self.mults += 1
        return self.exp[self.log[a] + self.log[b]]
    def inv(self, a):
        if a == 0: raise ZeroDivisionError
        return self.exp[(self.n-1) - self.log[a]]

def poly_mul(f, g, gf):
    if not f or not g: return []
    r = [0]*(len(f)+len(g)-1)
    for i,fi in enumerate(f):
        if fi == 0: continue
        for j,gj in enumerate(g):
            if gj: r[i+j] ^= gf.mul(fi, gj)
    return r

def poly_divmod(f, g, gf):
    """返回 (q, r)。q 的每个系数乘法算一次。"""
    f = f[:]
    while f and f[-1] == 0: f.pop()
    g = [c for c in g]
    while g and g[-1] == 0: g.pop()
    if not g: raise ZeroDivisionError
    if len(f) < len(g): return [], f
    q = [0]*(len(f)-len(g)+1)
    inv_lead = gf.inv(g[-1])
    while len(f) >= len(g):
        c = gf.mul(f[-1], inv_lead)     # 1 次乘法（含求逆的代价另算）
        d = len(f) - len(g)
        q[d] = c
        for i in range(len(g)):
            if g[i]: f[d+i] ^= gf.mul(c, g[i])   # 每项 1 次乘法
        while f and f[-1] == 0: f.pop()
    return q, f

def bm(syn, n_rounds, gf):
    """Berlekamp-Massey：返回 locator。数乘法。"""
    L = 0; m = 1; b = 1
    C = [1]; B = [1]
    for r in range(n_rounds):
        d = syn[r] if r < len(syn) else 0
        for i in range(1, L+1):
            if i < len(C): d ^= gf.mul(C[i], syn[r-i])      # L 次
        if d == 0:
            m += 1
        elif 2*L <= r:
            T = C[:]
            coef = gf.mul(d, gf.inv(b))                      # 1 次
            need = len(B)+m
            while len(C) < need: C.append(0)
            for i in range(len(B)):
                C[i+m] ^= gf.mul(coef, B[i])                 # len(B) 次
            L = r+1-L; B = T; b = d; m = 1
        else:
            coef = gf.mul(d, gf.inv(b))
            need = len(B)+m
            while len(C) < need: C.append(0)
            for i in range(len(B)):
                C[i+m] ^= gf.mul(coef, B[i])
            m += 1
    return C

def schur_cf(syn, n_rounds, gf):
    """Schur 连分数（Euclid 的连分数形式）：同时得 locator 和 evaluator。"""
    # r_{-1} = z^n, r_0 = S(z)
    r0 = [0]*(n_rounds+1); r0[n_rounds] = 1        # z^n
    r1 = syn[:]
    # 连分数递推：r_{i-1} = q_i r_i + r_{i+1}
    # 直到 deg(r_i) < (n+1)/2
    prev, cur = r0, r1
    half = (n_rounds+1)//2
    while len(cur) > half:
        q, rem = poly_divmod(prev, cur, gf)
        prev, cur = cur, rem
    # cur 是 locator 的倍数（差常数），prev 是 evaluator 的倍数
    return cur, prev

if __name__ == '__main__':
    for b, n in ((4, 8), (8, 10), (8, 20)):
        gf = GF(b)
        rnd = random.Random(42)
        syn = [rnd.randrange(1, gf.n) for _ in range(n)]
        gf.mults = 0; bm(syn, n, gf); m_bm = gf.mults
        gf.mults = 0; schur_cf(syn, n, gf); m_sc = gf.mults
        print(f'GF(2^{b}), n={n}:  BM={m_bm} 乘法, Schur={m_sc} 乘法  (3n²={3*n*n}, 2n²={2*n*n})')
