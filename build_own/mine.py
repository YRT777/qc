"""自造链路：发射 kmx 文本 → 自写仿真器 → 对照数学。规模 2 位地址、若干个输入。

约定：Z_POW q a 表示在 q=1 上加相位 exp(2πi·a)（圈）。这个约定待与官方验证器对齐。
"""
import math
import numpy as np

MASK = (1 << 64) - 1


def target(x):
    """1/sqrt(x) 的相位，单位：圈（2^-64 精度）。"""
    r = math.isqrt((1 << 130) // x)
    return ((r + 1) >> 1) & MASK


def emit(table):
    """地址 q0,q1；每个表值一条「等价判定 + 相位 + 反算」。只用 X / CCX / Z_POW。"""
    keys = sorted(table)
    lines = []
    for pos, i in enumerate(keys):
        b0, b1 = i & 1, (i >> 1) & 1
        anc = 2 + pos
        seq = []
        if not b0: seq.append("X q0")
        if not b1: seq.append("X q1")
        seq.append(f"CCX q0 q1 q{anc}")
        if not b0: seq.append("X q0")
        if not b1: seq.append("X q1")
        lines += seq
        lines.append(f"Z_POW q{anc} {table[i]:.17f}")
        lines += seq[::-1]          # 反算
    return lines


def simulate(lines, nq, start):
    dim = 1 << nq
    psi = np.zeros(dim, dtype=complex)
    psi[start] = 1.0
    idx = np.arange(dim)
    for ln in lines:
        t = ln.split()
        op = t[0]
        if op == 'X':
            q = int(t[1][1:])
            psi = psi[idx ^ (1 << q)]
        elif op == 'Z_POW':
            q = int(t[1][1:])
            a = float(t[2])
            psi[idx[((idx >> q) & 1) == 1]] *= np.exp(2j * np.pi * a)
        elif op == 'CCX':
            a_, b_, c_ = (int(x[1:]) for x in t[1:4])
            sel = idx[(((idx >> a_) & 1) == 1) & (((idx >> b_) & 1) == 1)]
            out = psi.copy()
            out[sel ^ (1 << c_)] = psi[sel]
            psi = out
        else:
            raise ValueError(f'未实现的算子 {op}')
    return psi


if __name__ == '__main__':
    table = {x: target(x) / 2**64 for x in (1, 2, 3)}
    lines = emit(table)
    nq = 2 + len(table)
    print(f'发射 {len(lines)} 条指令，{len(table)} 个表值，{nq} 个比特')
    okn = 0
    for x in sorted(table):
        psi = simulate(lines, nq, x)
        amp = psi[x]
        got = (np.angle(amp) / (2 * np.pi)) % 1.0
        want = table[x]
        ok = abs(got - want) < 1e-12 and abs(abs(amp) - 1) < 1e-9
        okn += ok
        print(f'  x={x}  期望 {want:.12f}  仿真 {got:.12f}  {"对" if ok else "错"}')
    print(f'通过 {okn}/{len(table)}')
