"""窗口受限的 GF(2^12) 乘加（MAC）：只有 wa 位乘数、wb 位被乘数有效。

若 dqi 的 77 CCX = 7×11，那这个模型应该给出 77。
"""
import sys
import numpy as np

ROOT = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo'
sys.path.insert(0, ROOT)
from uncompute import Builder

POLY = 0b1000100001101
N = 12


def gf_mul_classic(a, b, n=N, poly=POLY):
    r = 0
    for i in range(n):
        if (b >> i) & 1:
            r ^= a << i
    for k in range(2 * n - 2, n - 1, -1):
        if (r >> k) & 1:
            r ^= poly << (k - n)
    return r & ((1 << n) - 1)


def synth_mac(wa, wb, off_a=0, off_b=0):
    """acc += a·b，只有 a[off_a..off_a+wa)、b[off_b..off_b+wb) 参与。

    返回 gates, (a, b, acc), peak_qubits
    """
    bd = Builder()
    a = bd.qubits(N)
    bb = bd.qubits(N)
    acc = bd.qubits(N)
    g = []

    def I(x):
        return x if isinstance(x, (int, np.integer)) else int(x)
    def CX(x, y):
        bd.cx(x, y); g.append(('cx', I(x), I(y)))
    def CCX(x, y, z):
        bd.ccx(x, y, z); g.append(('ccx', I(x), I(y), I(z)))

    # 无进位乘（只用窗口内的位），结果直接累加进 acc（含进位到 x^12 以后的项先忽略）
    # 简化：把乘积写到临时，再约简进 acc —— 这里为了数 CCX，只做「乘 + 约简」的 CCX 部分
    P = bd.qubits(2 * N - 1)
    for i in range(wa):
        for j in range(wb):
            CCX(a[off_a + i], bb[off_b + j], P[i + off_a + j + off_b])
    # 约简（CX）+ 累加进 acc（CX）
    for m in range(2 * N - 1):
        e = 1 << m
        for k in range(2 * N - 2, N - 1, -1):
            if (e >> k) & 1:
                e ^= POLY << (k - N)
        for k in range(N):
            if (e >> k) & 1:
                CX(P[m], acc[k])
    # 反算 P
    for i in range(wa):
        for j in range(wb):
            CCX(a[off_a + i], bb[off_b + j], P[i + off_a + j + off_b])
    return g, (a, bb, acc), bd.peak_qubits


if __name__ == '__main__':
    print(f'{"wa":>3}{"wb":>4}{"CCX":>6}{"qubit":>7}{"ancilla":>9}')
    for wa, wb in ((12, 12), (7, 11), (7, 12), (6, 11), (8, 11)):
        g, (a, bb, acc), W = synth_mac(wa, wb)
        ccx = sum(1 for x in g if x[0] == 'ccx')
        print(f'{wa:>3}{wb:>4}{ccx:>6}{W:>7}{W - 2 * N:>9}')
    print()
    print('⇒ dqi 实测：一个 MAC 块 = 77 CCX，10 根临时区')
