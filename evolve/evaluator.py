"""评估器：把小任务电路编译、模拟、给分。基因组是一个 python 文件，导出 build(params) -> [kmx 行]。"""
import math, importlib.util, numpy as np

N = 256                      # 玩具规模：x 取 0..N-1，8 位地址
MASK = (1 << 64) - 1

def target_phase(x):
    r = math.isqrt((1 << 130) // max(x, 1))
    return ((r + 1) >> 1) & MASK

def simulate(lines, nq, start):
    dim = 1 << nq
    psi = np.zeros(dim, dtype=complex); psi[start] = 1.0
    idx = np.arange(dim)
    for ln in lines:
        t = ln.split(); op = t[0]
        if op == 'X':
            q = int(t[1][1:]); psi = psi[idx ^ (1 << q)]
        elif op == 'CX':
            a, b = int(t[1][1:]), int(t[2][1:])
            sel = idx[((idx >> a) & 1) == 1]
            out = psi.copy(); out[sel ^ (1 << b)] = psi[sel]; psi = out
        elif op == 'CCX':
            a, b, c = int(t[1][1:]), int(t[2][1:]), int(t[3][1:])
            sel = idx[(((idx >> a) & 1) == 1) & (((idx >> b) & 1) == 1)]
            out = psi.copy(); out[sel ^ (1 << c)] = psi[sel]; psi = out
        elif op == 'Z_POW':
            q = int(t[1][1:]); a = float(t[2])
            psi[idx[((idx >> q) & 1) == 1]] *= np.exp(2j * np.pi * a)
        else:
            raise ValueError(f'未实现 {op}')
    return psi

def evaluate(path, nq):
    """返回 (cost, 最大相位误差, 说明)。cost = Q × T，与官方同构。"""
    spec = importlib.util.spec_from_file_location('g', path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    lines = mod.build()
    ccx = sum(1 for l in lines if l.startswith('CCX'))
    zpow = sum(1 for l in lines if l.startswith('Z_POW'))
    cost = nq * (ccx + zpow * 5.3)          # 简化的官方口径
    worst = 0.0; dirty = 0
    for x in range(1, N):
        psi = simulate(lines, nq, x)
        amp = psi[x]
        if abs(amp) < 0.99:            # 辅助位没回到 0，或地址被改动
            dirty += 1
            continue
        got = (np.angle(amp) / (2 * np.pi)) % 1.0
        want = target_phase(x) / 2**64
        d = min(abs(got - want), 1 - abs(got - want))
        worst = max(worst, d)
    tag = f'ccx={ccx} zpow={zpow}'
    if dirty:
        tag += f' 脏态 {dirty} 个'
    return cost, worst, dirty, tag
