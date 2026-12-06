"""GF(2^n) 乘法器：合成 + 全量验证（拦截 Builder 的门调用 → 位并行仿真）。

金标准：古典 GF(2^n) 乘法（全量 n=4 的 256 组、n=12 抽样）。
"""
import sys
import numpy as np

ROOT = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo'
sys.path.insert(0, ROOT)
from uncompute import Builder


def gf_mul_classic(a, b, n, poly):
    r = 0
    for i in range(n):
        if (b >> i) & 1:
            r ^= a << i
    for k in range(2 * n - 2, n - 1, -1):
        if (r >> k) & 1:
            r ^= poly << (k - n)
    return r & ((1 << n) - 1)


def synth(n, poly):
    """返回 (gates, layout)；gates = [(op, qubits...)]"""
    b = Builder()
    a = b.qubits(n)
    bb = b.qubits(n)
    c = b.qubits(n)
    P = b.qubits(2 * n - 1)
    gates = []

    def CX(x, y):
        b.cx(x, y); gates.append(('cx', x, y))
    def CCX(x, y, z):
        b.ccx(x, y, z); gates.append(('ccx', x, y, z))

    for i in range(n):
        for j in range(n):
            CCX(a[i], bb[j], P[i + j])
    for m in range(2 * n - 1):
        e = 1 << m
        for k in range(2 * n - 2, n - 1, -1):
            if (e >> k) & 1:
                e ^= poly << (k - n)
        for k in range(n):
            if (e >> k) & 1:
                CX(P[m], c[k])
    for i in range(n):
        for j in range(n):
            CCX(a[i], bb[j], P[i + j])
    return gates, (a, bb, c, P), b.peak_qubits


def verify(n, poly, nsample=None, seed=1):
    gates, (a, bb, c, P), W = synth(n, poly)
    rng = np.random.default_rng(seed)
    if nsample is None:
        pairs = [(x, y) for x in range(1 << n) for y in range(1 << n)]
    else:
        pairs = [(int(rng.integers(0, 1 << n)), int(rng.integers(0, 1 << n)))
                 for _ in range(nsample)]
    S = len(pairs)
    v = [np.zeros(S, dtype=bool) for _ in range(W)]
    for i in range(n):
        v[a[i]] = np.array([(p[0] >> i) & 1 for p in pairs], dtype=bool)
        v[bb[i]] = np.array([(p[1] >> i) & 1 for p in pairs], dtype=bool)
    for g in gates:
        if g[0] == 'cx':
            v[g[2]] = v[g[2]] ^ v[g[1]]
        else:
            v[g[3]] = v[g[3]] ^ (v[g[1]] & v[g[2]])
    # 校验
    bad = 0
    for s, (x, y) in enumerate(pairs):
        got = sum(int(v[c[k]][s]) << k for k in range(n))
        want = gf_mul_classic(x, y, n, poly)
        if got != want:
            bad += 1
    # 顺带查 ancilla 是否清干净
    dirty = sum(int(v[q].any()) for q in P)
    return bad, S, len(gates), W, dirty


if __name__ == '__main__':
    for n, poly in ((3, 0b1011), (4, 0b10011)):
        bad, S, ng, W, dirty = verify(n, poly)
        tof = sum(1 for g in _g if False) if False else None
        print(f'n={n}  poly={bin(poly)}: 验证 {S} 组，错 {bad}，门 {ng}，qubit {W}，ancilla 残留 {dirty}')
