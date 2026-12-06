"""古典同步 EEA（用于对拍电路）+ 与 BM 的一致性检查。

同步 EEA（synchronized / one-step-per-iteration）：
    a = x^{2t}, b = S(x)
    每轮：q = lead(a)/lead(b)；a -= q·x^{deg a - deg b}·b
          若 deg(a) < deg(b)：swap(a,b)
    终止：deg(b) < t ⇒ σ = b（归一化后与 BM 的 σ 一致）
这里用「移位表示」：数组 A/B 的第 0 位始终是首项。
"""
import numpy as np
import kickmix as km

F = km.GF2Field(12)
T_HALF = 35          # 纠错能力 t
W = T_HALF + 1       # 每个多项式的字数


def strip_lead(p):
    """去掉头部（低索引）的 0"""
    i = 0
    while i < len(p) and p[i] == 0:
        i += 1
    return p[i:]


def tdeg(p):
    i = len(p) - 1
    while i >= 0 and p[i] == 0:
        i -= 1
    return i


def eea_sync(syn, t=T_HALF, n_iter=None):
    """标准 EEA（低次在前）。返回 sigma（低次在前）。"""
    a = [0] * (2 * t + 1)
    a[2 * t] = 1                      # a = x^{2t}
    b = list(syn)
    if n_iter is None:
        n_iter = 2 * t
    for _ in range(n_iter):
        # 保持 deg(a) >= deg(b)
        if tdeg(a) < tdeg(b):
            a, b = b, a
        da, db = tdeg(a), tdeg(b)
        if db < 0:
            break
        q = F.div(a[da], b[db])
        sh = da - db
        for i in range(db + 1):
            a[i + sh] = F.add(a[i + sh], F.mul(q, b[i]))
    sig = b[:tdeg(b) + 1] if tdeg(b) >= 0 else [1]
    return sig


if __name__ == '__main__':
    import sys
    sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/d15')
    from ibm_classic import bm_std, strip, F

    rng = np.random.default_rng(3)
    # 造真实 syndrome：随机错误
    alpha = 2
    pw = [1]
    for _ in range(4094):
        pw.append(F.mul(pw[-1], alpha))
    ok = 0
    trials = 5
    for t in range(trials):
        w_errors = int(rng.integers(1, 6))
        pos = rng.choice(4095, w_errors, replace=False)
        vals = rng.integers(1, 4096, w_errors)
        syn = [0] * 70
        for i in range(70):
            s = 0
            for j, v in zip(pos, vals):
                s = F.add(s, F.mul(int(v), pw[((i + 1) * int(j)) % 4095]))
            syn[i] = s
        sig_eea = strip(eea_sync(syn))
        sig_bm = strip(bm_std(syn, 70))
        # 比较归一化
        if len(sig_eea) == len(sig_bm):
            i1 = F.invert(sig_eea[-1]); i2 = F.invert(sig_bm[-1])
            n1 = [F.mul(c, i1) for c in sig_eea]
            n2 = [F.mul(c, i2) for c in sig_bm]
            same = n1 == n2
        else:
            same = False
        ok += same
        print(f'  案例{t}: deg(eea)={len(sig_eea)-1} deg(bm)={len(sig_bm)-1} 一致={same}')
    print(f'EEA vs BM: {ok}/{trials}')
