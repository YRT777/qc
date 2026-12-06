"""对真的 4×4 mul4_cond 做相位对比：我们的 vs 理想 vs 修好的 20 CCX 版。

布局：a=q0..3  b=q4..7  c=q8..15（8 位）  t=q16..19  ctrl=q20   共 21 比特
"""
import sys
sys.path.insert(0, 'src')
import numpy as np
import phase_check as PC

NQ = 21
A = [f'q{i}' for i in range(4)]
B = [f'q{4+i}' for i in range(4)]
C = [f'q{8+i}' for i in range(8)]
T = [f'q{16+i}' for i in range(4)]
CTRL = 'q20'


def build_buggy():
    """bm_round.py::mul4_cond 原样：每门 2 个 CCX，HMR 无前馈。"""
    L = []
    for i in range(4):
        for j in range(4):
            L.append(f'CCX {CTRL} {B[i]} q17')      # 复用两个临时位
            L.append(f'CCX q17 {A[j]} q18')
            L.append(f'CX q18 {C[i+j]}')
            L.append('HMR q17 b0')
            L.append('HMR q18 b1')
    return L


def build_fixed():
    """20 CCX：条件吸进 t，再无条件累加；HMR 逆序 + CZ 前馈。"""
    L = []
    for i in range(4):
        L.append(f'CCX {CTRL} {B[i]} {T[i]}')
    for i in range(4):
        for j in range(4):
            L.append(f'CCX {T[i]} {A[j]} {C[i+j]}')
    for i in reversed(range(4)):
        L.append(f'HMR {T[i]} b{i}')
    return L


def prep():
    """a、b、ctrl 全叠加，c 与 t 为 0。"""
    dim = 1 << NQ
    psi = np.zeros(dim, dtype=complex)
    for s in range(dim):
        if (s >> 8) & 0xFF or (s >> 16) & 0xF:
            continue
        psi[s] = 1
    return psi / np.linalg.norm(psi)


def ideal(psi):
    """无进位乘（GF(2) 多项式乘）：C[i+j] ^= (ctrl·b_i)·a_j。"""
    dim = 1 << NQ
    out = np.zeros(dim, dtype=complex)
    for s in range(dim):
        if abs(psi[s]) < 1e-12:
            continue
        ctrl = (s >> 20) & 1
        a = (s >> 0) & 0xF
        b = (s >> 4) & 0xF
        prod = 0
        if ctrl:
            for i in range(4):
                if (b >> i) & 1:
                    prod ^= a << i
        out[s ^ ((prod & 0xFF) << 8)] += psi[s]
    return out


if __name__ == '__main__':
    p0 = prep()
    idl = ideal(p0)
    for name, lines, fix in (('我们的（缺前馈）', build_buggy(), False),
                             ('修好的 20 CCX', build_fixed(), True)):
        try:
            L = PC.expand_hmr(lines, fix=fix)
        except ValueError as e:
            print(f'{name}: 展开失败 {e}')
            continue
        got = PC.apply(L, prep(), NQ)
        ov, ph = PC.overlap(idl, got)
        print(f'{name}: 与理想内积 {ov:.6f}   相位 {ph:+.2e}   CCX {sum(1 for x in lines if x.startswith("CCX"))}')
