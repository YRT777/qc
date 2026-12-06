"""路径仿真器：只支持 X/CX/CCX/Z_POW（无叠加、无测量），可支持任意比特数。

状态 = (基态整数, 相位累积)，每个输入 x 走一条路径。
"""
import math
MASK = (1 << 64) - 1

def target_frac(x):
    if x == 0: return 0.0
    r = math.isqrt((1 << 130) // x)
    return (((r + 1) >> 1) & MASK) / 2.0**64

def run(lines, nq, start):
    st = start
    ph = 0.0
    for ln in lines:
        t = ln.split(); op = t[0]
        if op == 'X':
            st ^= 1 << int(t[1][1:])
        elif op == 'CX':
            a, b = int(t[1][1:]), int(t[2][1:])
            if (st >> a) & 1: st ^= 1 << b
        elif op == 'CCX':
            a, b, c = int(t[1][1:]), int(t[2][1:]), int(t[3][1:])
            if ((st >> a) & 1) and ((st >> b) & 1): st ^= 1 << c
        elif op == 'Z_POW':
            q = int(t[1][1:]); ang = float(t[2])
            if (st >> q) & 1: ph += ang
        else:
            raise ValueError(op)
    return st, ph % 1.0

def check(lines, nq, xbits, nmax=256, tol=1e-6):
    """地址寄存器放 q0..q(xbits-1)，其余必须回到 0。"""
    worst = 0.0; dirty = 0
    for x in range(nmax):
        st, ph = run(lines, nq, x)
        if st != x:
            dirty += 1; continue
        want = target_frac(x)
        d = abs(ph - want)
        d = min(d, 1 - d)
        worst = max(worst, d)
    return worst, dirty

if __name__ == '__main__':
    import importlib.util, sys
    path = sys.argv[1] if len(sys.argv) > 1 else 'evolve/genomes/genome_v6_xor.py'
    spec = importlib.util.spec_from_file_location('g', path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    ls = m.build()
    ccx = sum(1 for l in ls if l.startswith('CCX'))
    zp = sum(1 for l in ls if l.startswith('Z_POW'))
    w, d = check(ls, 12, 8)
    print(f'{path}: cost={12*(ccx+5.3*zp):,.0f}  ccx={ccx} zpow={zp}  误差={w:.2e}  脏={d}')
