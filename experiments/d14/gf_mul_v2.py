"""GF(2^n) 乘法器 v2：LSB-first 逐位乘加（ancilla 只要 n+1，不是 2n-1）。

算法：
  acc = 0
  for i in 0..n-1:
      if a_i: acc ^= b            （n 个 CCX）
      b ← b·x mod p               （移位用 CX=免费；溢出位 ovf 决定是否 XOR p 的低位）
  返回 acc = a·b。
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


def synth_v2(n, poly):
    b = Builder()
    a = b.qubits(n)
    bb = b.qubits(n)        # 会被改成 b·x^k
    acc = b.qubits(n)       # 输出
    ovf = b.qubits(1)[0]
    gates = []

    def I(q):
        return q if isinstance(q, (int, np.integer)) else int(q)

    def CX(x, y):
        b.cx(x, y); gates.append(('cx', I(x), I(y)))
    def CCX(x, y, z):
        b.ccx(x, y, z); gates.append(('ccx', I(x), I(y), I(z)))
    def X(q):
        b.x(q); gates.append(('x', I(q)))

    for i in range(n):
        # 1) if a_i: acc ^= bb
        for j in range(n):
            CCX(a[i], bb[j], acc[j])
        if i == n - 1:
            break
        # 2) bb ← bb·x mod p
        # 移位必须用 SWAP（CX 链会累加）
        b.swap(bb[n - 1], ovf); gates.append(('sw', I(bb[n - 1]), I(ovf)))
        for j in range(n - 1, 0, -1):
            b.swap(bb[j - 1], bb[j]); gates.append(('sw', I(bb[j - 1]), I(bb[j])))
        b.r(bb[0]); gates.append(('r', I(bb[0])))
        # 3) if ovf: bb ^= poly 的低 n 位
        low = poly & ((1 << n) - 1)
        for j in range(n):
            if (low >> j) & 1:
                CX(ovf, bb[j])
        b.r(ovf); gates.append(('r', I(ovf)))     # 复位 ovf（约简后 bb[n-1] 已变，不能再用）
    return gates, (a, bb, acc), b.peak_qubits


def verify(n, poly, nsample=None, seed=3):
    gates, (a, bb, acc), W = synth_v2(n, poly)
    rng = np.random.default_rng(seed)
    pairs = ([(x, y) for x in range(1 << n) for y in range(1 << n)]
             if nsample is None else
             [(int(rng.integers(0, 1 << n)), int(rng.integers(0, 1 << n))) for _ in range(nsample)])
    S = len(pairs)
    v = [np.zeros(S, dtype=bool) for _ in range(W)]
    for i in range(n):
        v[a[i]] = np.array([(p[0] >> i) & 1 for p in pairs], dtype=bool)
        v[bb[i]] = np.array([(p[1] >> i) & 1 for p in pairs], dtype=bool)
    for g in gates:
        if g[0] == 'cx':
            v[g[2]] = v[g[2]] ^ v[g[1]]
        elif g[0] == 'ccx':
            v[g[3]] = v[g[3]] ^ (v[g[1]] & v[g[2]])
        elif g[0] == 'x':
            v[g[1]] = ~v[g[1]]
        elif g[0] == 'r':
            v[g[1]] = np.zeros(S, dtype=bool)
        elif g[0] == 'sw':
            v[g[1]], v[g[2]] = v[g[2]].copy(), v[g[1]].copy()
    bad = 0
    for s, (x, y) in enumerate(pairs):
        got = sum(int(v[acc[k]][s]) << k for k in range(n))
        if got != gf_mul_classic(x, y, n, poly):
            bad += 1
    return bad, S, sum(1 for g in gates if g[0] == 'ccx'), W


if __name__ == '__main__':
    for n, poly in ((3, 0b1011), (4, 0b10011), (8, 0b100011011)):
        bad, S, tof, W = verify(n, poly)
        print(f'n={n}: 验证 {S} 组，错 {bad}  CCX {tof}  qubit {W}（ancilla {W-2*n}）')
    bad, S, tof, W = verify(12, 0b1000100001101, nsample=4096)
    print(f'n=12: 抽样 {S} 组，错 {bad}  CCX {tof}  qubit {W}（ancilla {W-2*n}）')
