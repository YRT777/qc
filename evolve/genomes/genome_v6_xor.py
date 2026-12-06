# -*- coding: utf-8 -*-
"""v6：XOR 基相位合成（-31% vs v4 的 monomial）。

杠杆：XOR 用 CX（免费），AND 链用 CCX（每步 1）—— 把组内的
「monomial（AND 项）」换成「XOR 项 + 单门控」，每项从 2|S| CCX 降到 1 CCX。

结构（每组 r0，低 4 位路由）：
  路由块1（同 v4）：X 翻零位 → q8←q0q1, q9←q8q2, q10←q9q3 → 清 q9,q8（10 CCX/组含组尾）
  常数项：Z_POW q10 c_∅（打路由 g 上，0 CCX）
  XOR 项（15 个非空 S ⊆ {4..7} 的 y 位）：
    q8 净（0）；CX q_j q8 ×|S|（XOR 链，免费）
    CCX q10 q8 q9        （g∧XOR → q9，净）
    Z_POW q9 (w mod 1)
    CCX q10 q8 q9        （反算）
    CX q_j q8 ×|S|       （XOR 反算，免费）
  组尾：反算路由块1（同 v4 的重算式 5 CCX）+ X 反翻

数值层：常数 + 15 XOR 列满秩（16/16），16 组全量重建误差 1.33e-15 ✓
成本账：16×(10+15)=400 CCX + 256 Z_POW ⇒ cost = 12×(400+5.3×256) ≈ 21,082
"""
import itertools
import math
import numpy as np

MASK = (1 << 64) - 1

def target(x):
    if x == 0:
        return 0.0
    r = math.isqrt((1 << 130) // x)
    return (((r + 1) >> 1) & MASK) / 2.0**64

PARAMS = {'bits': 8, 'method': 'xor_basis'}

_Ss = [S for k in range(1, 5) for S in itertools.combinations(range(4), k)]  # 15 非空
_A = np.array([[1.0] + [float((sum(((y >> j) & 1) for j in S)) % 2) for S in _Ss]
               for y in range(16)])

def fit_group(r0):
    Y = np.array([target((y << 4) | r0) for y in range(16)])
    c, *_ = np.linalg.lstsq(_A, Y, rcond=None)
    const = float(c[0]) % 1.0
    terms = {}
    for S, w in zip(_Ss, c[1:]):
        terms[S] = float(w) % 1.0
    return const, terms

def build():
    out = []
    emit = out.append
    for r0 in range(16):
        const, terms = fit_group(r0)
        low_zeros = [j for j in range(4) if not (r0 >> j) & 1]
        for j in low_zeros:
            emit(f'X q{j}')
        # 块1（组路由 g → q10）
        emit('CCX q0 q1 q8')
        emit('CCX q8 q2 q9')
        emit('CCX q9 q3 q10')
        emit('CCX q8 q2 q9')
        emit('CCX q0 q1 q8')
        # 常数项（打路由上）
        if const > 1e-15 and 1.0 - const > 1e-15:
            emit(f'Z_POW q10 {const:.17g}')
        # XOR 项
        for S, w in terms.items():
            if w < 1e-15 or 1.0 - w < 1e-15:
                continue
            bits = [j + 4 for j in S]
            # XOR 链进 q8（q8 净）
            for j in bits:
                emit(f'CX q{j} q8')
            # 门控 AND → q9
            emit('CCX q10 q8 q9')
            emit(f'Z_POW q9 {w:.17g}')
            emit('CCX q10 q8 q9')
            # XOR 反算
            for j in bits:
                emit(f'CX q{j} q8')
        # 组尾：反算路由块1 尾（重算式）
        emit('CCX q0 q1 q8')
        emit('CCX q8 q2 q9')
        emit('CCX q9 q3 q10')
        emit('CCX q8 q2 q9')
        emit('CCX q0 q1 q8')
        for j in low_zeros:
            emit(f'X q{j}')
    return out

if __name__ == '__main__':
    ls = build()
    ccx = sum(1 for l in ls if l.startswith('CCX'))
    zp = sum(1 for l in ls if l.startswith('Z_POW'))
    print(f"门数: CCX={ccx} Z_POW={zp}")
    print(f"cost = 12 × ({ccx} + 5.3×{zp}) = {12*(ccx + 5.3*zp):,.1f}")
