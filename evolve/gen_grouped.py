"""参数化分组查表：按低 b 位分 2^b 组，组内对高 (8-b) 位做 Walsh 展开。

控制位多的项用 AND 阶梯（每加一位 1 个 CCX），精确计入 CCX。
"""
import itertools, math
import numpy as np

MASK = (1 << 64) - 1
def target(x):
    if x == 0: return 0.0
    r = math.isqrt((1 << 130) // x)
    return (((r + 1) >> 1) & MASK) / 2.0**64

def emit_group(out, b, g, k):
    """b: 低位数（路由位），k: 高位数（组内项）。"""
    Ss = [S for r in range(1, k + 1) for S in itertools.combinations(range(k), r)]
    A = np.array([[1.0] + [float(sum((y >> j) & 1 for j in S) % 2) for S in Ss] for y in range(1 << k)])
    for r0 in range(1 << b):
        Y = np.array([target((y << b) | r0) for y in range(1 << k)])
        c, *_ = np.linalg.lstsq(A, Y, rcond=None)
        # 路由：把 [低 b 位 == r0] 算进 anc0
        low = [j for j in range(b) if not (r0 >> j) & 1]
        for j in low: out.append(f'X q{j}')
        # AND 阶梯 b-1 个 CCX 进 anc0
        anc0 = 8
        prev = None
        ladder = []
        for idx, j in enumerate(range(b)):
            if idx == 0: prev = ('w', j)
            else:
                tgt = anc0 if idx == b - 1 else (9 + idx - 1)
                out.append(f'CCX q{prev[1]} q{j} q{tgt}')
                ladder.append((prev[1], j, tgt)); prev = ('n', tgt)
        # 常数项
        const = float(c[0]) % 1.0
        if 1e-15 < const < 1 - 1e-15:
            out.append(f'Z_POW q{anc0} {const:.17g}')
        # 各项：先用 AND 阶梯算 Π b_j 到工作位，再 Z_POW，再反算
        wp = 8 + b - 1
        for S, w in zip(Ss, c[1:]):
            w = float(w) % 1.0
            if not (1e-15 < w < 1 - 1e-15): continue
            # 先算出组内谓词：需要 anc0 ∧ Π
            cur = anc0; made = []
            for pos, j in enumerate(S):
                jj = b + j
                tgt = wp + pos
                out.append(f'CCX q{cur} q{jj} q{tgt}')
                made.append(tgt); cur = tgt
            out.append(f'Z_POW q{cur} {w:.17g}')
            for tgt in reversed(made):
                pass
            # 反算
            for pos, j in reversed(list(enumerate(S))):
                jj = b + j
                cur_prev = anc0 if pos == 0 else wp + pos - 1
                out.append(f'CCX q{cur_prev} q{jj} q{wp+pos}')
        # 反算路由阶梯
        for a, bb, tgt in reversed(ladder):
            out.append(f'CCX q{a} q{bb} q{tgt}')
        for j in low: out.append(f'X q{j}')

def build(b):
    out = []
    emit_group(out, b, 1 << b, 8 - b)
    return out

if __name__ == '__main__':
    import pathsim
    for b in (3, 4, 5):
        ls = build(b)
        ccx = sum(1 for l in ls if l.startswith('CCX'))
        zp = sum(1 for l in ls if l.startswith('Z_POW'))
        nq = 8 + b - 1 + (8 - b)
        w, d = pathsim.check(ls, nq, 8)
        print(f'b={b}  组数={1<<b}  nq={nq}  ccx={ccx} zpow={zp}  cost={nq*(ccx+5.3*zp):,.0f}  误差={w:.2e} 脏={d}')
