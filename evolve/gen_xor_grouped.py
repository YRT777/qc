"""v6 的 XOR 技巧 + 参数化分组：按低 b 位分组，组内 XOR 项固定 2 CCX。

每项：CX 链（|S| 对，免费）→ CCX 门控 → Z_POW → CCX 反算 → CX 链反算
路由：b-1 个 CCX 算 [低 b 位 == r0]，组尾反算
"""
import itertools, math
import numpy as np

MASK = (1 << 64) - 1
def target(x):
    if x == 0: return 0.0
    r = math.isqrt((1 << 130) // x)
    return (((r + 1) >> 1) & MASK) / 2.0**64

def build(b):
    k = 8 - b
    Ss = [S for r in range(1, k + 1) for S in itertools.combinations(range(k), r)]
    A = np.array([[1.0] + [float(sum((y >> j) & 1 for j in S) % 2) for S in Ss]
                  for y in range(1 << k)])
    out = []
    ANCX, SCR, GATE = 8, 8 + (b - 1), 8 + (b - 1) + 1     # 路由链 / XOR 暂存 / 门控位
    for r0 in range(1 << b):
        Y = np.array([target((y << b) | r0) for y in range(1 << k)])
        c, *_ = np.linalg.lstsq(A, Y, rcond=None)
        low = [j for j in range(b) if not (r0 >> j) & 1]
        for j in low: out.append(f'X q{j}')
        # 路由链：q_j1 ∧ q_j2 → ... → ANCX；b=1 时选择子是 q0
        prev = 0
        if b >= 2:
            for idx in range(1, b):
                tgt = ANCX + idx - 1
                out.append(f'CCX q{prev} q{idx} q{tgt}')
                prev = tgt
        const = float(c[0]) % 1.0
        if 1e-15 < const < 1 - 1e-15:
            out.append(f'Z_POW q{prev} {const:.17g}')
        for S, w in zip(Ss, c[1:]):
            w = float(w) % 1.0
            if not (1e-15 < w < 1 - 1e-15): continue
            for j in S: out.append(f'CX q{b+j} q{SCR}')
            out.append(f'CCX q{prev} q{SCR} q{GATE}')
            out.append(f'Z_POW q{GATE} {w:.17g}')
            out.append(f'CCX q{prev} q{SCR} q{GATE}')
            for j in S: out.append(f'CX q{b+j} q{SCR}')
        if b >= 2:
            prev = 0
            for idx in reversed(range(1, b)):
                tgt = ANCX + idx - 1
                out.append(f'CCX q{prev} q{idx} q{tgt}')
        for j in low: out.append(f'X q{j}')
    return out, GATE + 1, GATE

if __name__ == '__main__':
    import pathsim
    for b in (1, 2, 3, 4):
        ls, nq, _ = build(b)
        ccx = sum(1 for l in ls if l.startswith('CCX'))
        zp = sum(1 for l in ls if l.startswith('Z_POW'))
        w, d = pathsim.check(ls, nq, 8)
        print(f'b={b} 组={1<<b} nq={nq} ccx={ccx} zp={zp} cost={nq*(ccx+5.3*zp):,.0f} 误差={w:.2e} 脏={d}')
