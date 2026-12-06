"""小的 RS 码玩具：GF(2^4)，n=15，k=11（纠 2 个错）。

目的：先用经典实现验证「BM 解码」正确，再对比「迭代解码」，最后翻译成电路。

GF(2^4)：本原多项式 x^4 + x + 1（0x13）
"""
import numpy as np

# ---------- GF(2^4) 算术 ----------
PRIM = 0b10011   # x^4 + x + 1

def gf_mul(a, b):
    r = 0
    while b:
        if b & 1: r ^= a
        b >>= 1
        a <<= 1
        if a & 0x10: a ^= PRIM
    return r & 0xF

def gf_pow(a, e):
    r = 1
    for _ in range(e):
        r = gf_mul(r, a)
    return r

def gf_inv(a):
    assert a != 0
    return gf_pow(a, 14)   # a^(2^4-2) = a^14

# 生成元 α=2
ALPHA = 2
EXP = [1]*15
for i in range(1, 15):
    EXP[i] = gf_mul(EXP[i-1], ALPHA)
LOG = {v: i for i, v in enumerate(EXP)}

# ---------- RS 编码（系统码） ----------
N, K = 15, 11
NSYM = N - K   # 4 个校验符号 → 纠 2 个错

def rs_encode(msg):
    """msg: K 个符号。返回 N 个符号（系统码：前 K 个是 msg）。"""
    # 生成多项式 g(x) = Π_{i=0}^{NSYM-1} (x - α^i)
    g = [1]
    for i in range(NSYM):
        # 低到高：g *= (x + α^i)  ⇒  new[j] += c·α^i（常数项），new[j+1] += c（x 项）
        new = [0]*(len(g)+1)
        for j, c in enumerate(g):
            new[j] ^= gf_mul(c, EXP[i])
            new[j+1] ^= c
        g = new
    # 系统码：msg * x^NSYM mod g
    # 低到高：m(x)·x^NSYM 的系数在 index NSYM..NSYM+K-1
    msg_ext = [0]*(K + NSYM)
    for i, c in enumerate(msg): msg_ext[i + NSYM] = c
    # 用 g 的长除法（g 的最高项是 x^NSYM，系数 1）
    for i in range(K + NSYM - 1, NSYM - 1, -1):
        coef = msg_ext[i]
        if coef:
            for j in range(len(g)):
                msg_ext[i - NSYM + j] ^= gf_mul(g[j], coef)
    parity = msg_ext[:NSYM]
    return parity + list(msg)   # 低到高：c(x)=m(x)x^NSYM+r(x) ⇒ r 在前（0..NSYM-1），m 在后

def rs_syndromes(codeword):
    """S_i = c(α^i)（GF 加法 = XOR，不是整数加法！）"""
    out = []
    for i in range(NSYM):
        v = 0
        for j, c in enumerate(codeword):
            v ^= gf_mul(c, gf_pow(ALPHA, (i * j) % 15))
        out.append(v)
    return out

# ---------- BM 解码 ----------
def berlekamp_massey(synd):
    """返回连接多项式 Λ(x)（系数从低到高）。"""
    n = len(synd)
    C = [1]; B = [1]
    L = 0; m = 1; b = 1
    for i in range(n):
        d = synd[i]
        for j in range(1, L+1):
            if j < len(C): d ^= gf_mul(C[j], synd[i-j])
        if d == 0:
            m += 1
        elif 2*L <= i:
            T = C[:]
            coef = gf_mul(d, gf_inv(b))
            # C -= coef * x^m * B
            need = len(B) + m
            while len(C) < need: C.append(0)
            for j in range(len(B)):
                C[j+m] ^= gf_mul(coef, B[j])
            L = i + 1 - L; B = T; b = d; m = 1
        else:
            coef = gf_mul(d, gf_inv(b))
            need = len(B) + m
            while len(C) < need: C.append(0)
            for j in range(len(B)):
                C[j+m] ^= gf_mul(coef, B[j])
            m += 1
    return C[:L+1]

def chien_search(Lam):
    """找 Λ 的根：Λ(α^{-i}) = 0 → 位置 i 有错。"""
    pos = []
    for i in range(N):
        x = gf_pow(ALPHA, (15 - i) % 15)   # α^{-i}
        v = 0
        for j, c in enumerate(Lam):
            v ^= gf_mul(c, gf_pow(x, j))
        if v == 0: pos.append(i)
    return pos

def forney(Lam, synd, err_pos):
    """Forney 求错误值（简化：用 Ω(x) = S(x)Λ(x) mod x^NSYM）"""
    # Ω = S·Λ mod x^{NSYM}
    S = synd[:] + [0]*8
    Om = [0]*(NSYM)
    for i in range(NSYM):
        v = 0
        for j in range(i+1):
            if j < len(Lam): v ^= gf_mul(Lam[j], S[i-j])
        Om[i] = v
    # Λ'(x)（形式导数）
    Lp = [gf_mul(Lam[j], j % 2) if j < len(Lam) else 0 for j in range(1, len(Lam))]
    vals = []
    for pos in err_pos:
        xinv = gf_pow(ALPHA, (15 - pos) % 15)
        # e = -x·Ω(x^-1)/Λ'(x^-1)
        num = 0
        for j, c in enumerate(Om):
            num ^= gf_mul(c, gf_pow(xinv, j))
        den = 0
        for j, c in enumerate(Lp):
            den ^= gf_mul(c, gf_pow(xinv, j))
        e = gf_mul(gf_mul(gf_inv(xinv), num), gf_inv(den)) if den else 0   # X·Ω(X⁻¹)/Λ'(X⁻¹)
        vals.append(e)
    return vals

def rs_decode(received):
    synd = rs_syndromes(received)
    if all(s == 0 for s in synd):
        return list(received), []
    Lam = berlekamp_massey(synd)
    pos = chien_search(Lam)
    if len(pos) != len(Lam) - 1:
        return None, pos   # 失败
    vals = forney(Lam, synd, pos)
    out = list(received)
    for p, v in zip(pos, vals):
        out[p] ^= v
    return out, pos


if __name__ == '__main__':
    rng = np.random.default_rng(0)
    ok = 0; total = 200
    for trial in range(total):
        msg = [int(x) for x in rng.integers(0, 16, K)]
        cw = rs_encode(msg)
        # 加 t 个错（t ≤ 2）
        t = int(rng.integers(0, 3))
        rcv = list(cw)
        pos = rng.choice(N, size=t, replace=False)
        for p in pos:
            rcv[p] ^= int(rng.integers(1, 16))
        dec, dpos = rs_decode(rcv)
        if dec is not None and dec == cw:
            ok += 1
    print(f'RS(15,11) GF(2^4) 解码：{ok}/{total} 正确（{ok/total*100:.1f}%）')
    print(f'  理论：1-2 个错应全对（t≤2）')
