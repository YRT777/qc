"""古典 iBM（无求逆 BM）+ 与标准 BM 的对拍。

iBM：σ_new = b·σ − d·x^m·τ（两边同乘 b，避免除法）
     若 d≠0 且 2L≤r：τ←σ, b←d, L←r+1−L, m←1；否则 m+=1
性质：σ 只差整体标量 ⇒ 根不变。
"""
import numpy as np
import kickmix as km

F = km.GF2Field(12)


def bm_std(syn, n_syn):
    sigma = [1]; prev = [1]; L = 0; m = 1; b = 1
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


def bm_invfree(syn, n_syn):
    """iBM：不做除法，σ 带标量因子"""
    sigma = [1]; tau = [1]; L = 0; m = 1; b = 1
    for r in range(n_syn):
        d = syn[r]
        for i in range(1, L + 1):
            if i < len(sigma):
                d = F.add(d, F.mul(sigma[i], syn[r - i]))
        # σ_new = b·σ − d·x^m·τ
        t = [F.mul(b, c) for c in sigma]
        t += [0] * max(0, len(tau) + m - len(t))
        for i, c in enumerate(tau):
            t[i + m] = F.add(t[i + m], F.mul(d, c))
        if d != 0 and 2 * L <= r:
            L = r + 1 - L
            tau = sigma[:]
            b = d
            m = 1
        else:
            m += 1
        sigma = t
    return sigma[:L + 1]


def strip(p):
    while len(p) > 1 and p[-1] == 0:
        p = p[:-1]
    return p


def same_roots_up_to_scale(p, q):
    """两个多项式的根集合是否相同（允许整体标量）"""
    p = strip(p[:]); q = strip(q[:])
    if len(p) != len(q):
        return False
    # 归一并比较
    ip = F.invert(p[-1]); iq = F.invert(q[-1])
    pn = [F.mul(c, ip) for c in p]
    qn = [F.mul(c, iq) for c in q]
    return pn == qn


if __name__ == '__main__':
    rng = np.random.default_rng(5)
    ok = 0
    trials = 200
    for t in range(trials):
        # 随机 4 个 syndrome（GF(2^12)），用 GF(2^4) 规模不匹配，这里用真实位宽但少轮
        syn = [int(rng.integers(0, 4096)) for _ in range(8)]
        s1 = bm_std(syn, 8)
        s2 = bm_invfree(syn, 8)
        if same_roots_up_to_scale(s1, s2):
            ok += 1
    print(f'iBM vs 标准 BM（8 轮，根集合相同）: {ok}/{trials}')
