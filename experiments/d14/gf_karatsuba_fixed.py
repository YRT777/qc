"""GF(2^12) Karatsuba（修好版）：减 z0/z2 用 c 的位间 CX，不用重算。

历史：`gf12_karatsuba2.py` 的 docstring 说 108 CCX，实际是 180（第 4 步重算 z0/z2 花了 72）。
本文件把它修成真的 108。
"""
import sys
import numpy as np

ROOT = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo'
sys.path.insert(0, ROOT)
from uncompute import Builder

H = 6
N = 12
POLY = 0b1000100001101      # x^12 + x^6 + x^4 + x + 1


def gf_mul_classic(a, b, n=N, poly=POLY):
    r = 0
    for i in range(n):
        if (b >> i) & 1:
            r ^= a << i
    for k in range(2 * n - 2, n - 1, -1):
        if (r >> k) & 1:
            r ^= poly << (k - n)
    return r & ((1 << n) - 1)


def synth():
    b = Builder()
    a = b.qubits(N)
    bb = b.qubits(N)
    c = b.qubits(2 * N)          # 24 位：低 12 = z0，高 12 = z2，中间叠 z1
    t = b.qubits(N)              # a0+a1, b0+b1
    g = []

    def I(x):
        return x if isinstance(x, (int, np.integer)) else int(x)
    def CX(x, y):
        b.cx(x, y); g.append(('cx', I(x), I(y)))
    def CCX(x, y, z):
        b.ccx(x, y, z); g.append(('ccx', I(x), I(y), I(z)))

    # 临时 t
    for i in range(H):
        CX(a[i], t[i]); CX(a[H + i], t[i])
        CX(bb[i], t[H + i]); CX(bb[H + i], t[H + i])
    # 1) c[0..11] += a0·b0
    for i in range(H):
        for j in range(H):
            CCX(bb[j], a[i], c[i + j])
    # 2) c[12..23] += a1·b1
    for i in range(H):
        for j in range(H):
            CCX(bb[H + j], a[H + i], c[12 + i + j])
    # 3) c[6..17] += (a0+a1)(b0+b1)
    for i in range(H):
        for j in range(H):
            CCX(t[H + j], t[i], c[6 + i + j])
    # 4) 减 z0（在 c[0..11]）、减 z2（在 c[12..23]）—— 用 CX，降序避免读到改过的位
    for i in range(N - 1, -1, -1):
        CX(c[i], c[6 + i])
    for i in range(N - 1, -1, -1):
        CX(c[12 + i], c[6 + i])
    # 5) 清临时 t
    for i in range(H):
        CX(a[H + i], t[i]); CX(a[i], t[i])
        CX(bb[H + i], t[H + i]); CX(bb[i], t[H + i])
    # 6) 模约简 —— 这里先不接，只验证「无进位乘」的正确性
    return g, (a, bb, c), b.peak_qubits


def verify(nsample=4096, seed=5):
    g, (a, bb, c), W = synth()
    rng = np.random.default_rng(seed)
    pairs = [(int(rng.integers(0, 1 << N)), int(rng.integers(0, 1 << N)))
             for _ in range(nsample)]
    S = len(pairs)
    v = [np.zeros(S, dtype=bool) for _ in range(W)]
    for i in range(N):
        v[a[i]] = np.array([(p[0] >> i) & 1 for p in pairs], dtype=bool)
        v[bb[i]] = np.array([(p[1] >> i) & 1 for p in pairs], dtype=bool)
    for x in g:
        if x[0] == 'cx':
            v[x[2]] = v[x[2]] ^ v[x[1]]
        else:
            v[x[3]] = v[x[3]] ^ (v[x[1]] & v[x[2]])
    bad = 0
    for s, (x, y) in enumerate(pairs):
        got = sum(int(v[c[k]][s]) << k for k in range(2 * N))
        # 无进位乘（未约简）
        want = 0
        for i in range(N):
            if (x >> i) & 1:
                want ^= y << i
        if got != want:
            bad += 1
    ccx = sum(1 for x in g if x[0] == 'ccx')
    cx = sum(1 for x in g if x[0] == 'cx')
    return bad, S, ccx, cx, W


if __name__ == '__main__':
    bad, S, ccx, cx, W = verify()
    print(f'验证 {S} 组：错 {bad}  CCX={ccx}  CX={cx}  qubit={W}')
    print(f'（历史版本 180 CCX；本次目标 108）')
