# -*- coding: utf-8 -*-
"""v9：单组满 ANF。Q=9、0 CCX、255 Z_POW ⇒ cost 12,164。

原理：不分任何组，直接把 f(x) 在 8 个比特上做 ANF 展开
      f(x) - f(0) = Σ_{S≠∅} w_S · parity_S(x)
每组项的 parity 用 CX 链写进 SCR（免费），Z_POW 打在 SCR 上——
单组时 SCR 的 parity 本身就是触发条件，不需要门控 ⇒ 每项 0 CCX。
"""
import itertools, math
import numpy as np

MASK = (1 << 64) - 1
def target(x):
    if x == 0: return 0.0
    r = math.isqrt((1 << 130) // x)
    return (((r + 1) >> 1) & MASK) / 2.0**64

BITS = 8
SCR = 8                       # 唯一的辅助位

def anf_coeffs():
    """解 2^8×2^8 的 ANF 线性系统，返回 (常数, {S: w})。"""
    Ss = [S for r in range(1, BITS + 1) for S in itertools.combinations(range(BITS), r)]
    A = np.array([[1.0] + [float(sum((x >> j) & 1 for j in S) % 2) for S in Ss]
                  for x in range(1 << BITS)])
    Y = np.array([target(x) for x in range(1 << BITS)])
    c, *_ = np.linalg.lstsq(A, Y, rcond=None)
    return float(c[0]) % 1.0, [(S, float(w) % 1.0) for S, w in zip(Ss, c[1:])], np.max(np.abs(A @ c - Y))

def build():
    const, terms, err = anf_coeffs()
    out = []
    for S, w in terms:
        if not (1e-15 < w < 1 - 1e-15):
            continue
        for j in S: out.append(f'CX q{j} q{SCR}')
        out.append(f'Z_POW q{SCR} {w:.17g}')
        for j in S: out.append(f'CX q{j} q{SCR}')
    return out

if __name__ == '__main__':
    import sys; sys.path.insert(0, 'evolve')
    import pathsim
    ls = build()
    ccx = sum(1 for l in ls if l.startswith('CCX'))
    zp = sum(1 for l in ls if l.startswith('Z_POW'))
    nq = BITS + 1
    w, d = pathsim.check(ls, nq, BITS)
    print(f'Q={nq}  ccx={ccx}  zpow={zp}  cost={nq*(ccx+5.3*zp):,.0f}  误差={w:.2e}  脏={d}')
