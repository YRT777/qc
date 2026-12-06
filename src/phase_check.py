"""能用来看见相位的检查器：把小电路当酉算子，作用在叠加态上，比对版本。

支持算子：X / CX / CCX / CZ / Z / Z_POW
HMR 不做真测量，按等价酉处理：
  fix=True   HMR 之后有修正 => 等价于反向 Toffoli（把临时位清回 0，无残留相位）
  fix=False  HMR 之后无修正 => 等价于在控制位上留一层 CZ（相位反冲没清）
"""
import numpy as np


def apply(lines, psi, nq):
    dim = 1 << nq
    idx = np.arange(dim)
    for ln in lines:
        t = ln.split()
        op = t[0]
        if op == 'X':
            psi = psi[idx ^ (1 << int(t[1][1:]))]
        elif op == 'CX':
            a, b = int(t[1][1:]), int(t[2][1:])
            sel = idx[((idx >> a) & 1) == 1]
            out = psi.copy()
            out[sel ^ (1 << b)] = psi[sel]
            psi = out
        elif op in ('CCX', 'TOF'):
            a, b, c = int(t[1][1:]), int(t[2][1:]), int(t[3][1:])
            sel = idx[(((idx >> a) & 1) == 1) & (((idx >> b) & 1) == 1)]
            out = psi.copy()
            out[sel ^ (1 << c)] = psi[sel]
            psi = out
        elif op == 'CZ':
            a, b = int(t[1][1:]), int(t[2][1:])
            m = (((idx >> a) & 1) == 1) & (((idx >> b) & 1) == 1)
            psi = psi.copy()
            psi[m] *= -1
        elif op == 'Z':
            a = int(t[1][1:])
            psi = psi.copy()
            psi[((idx >> a) & 1) == 1] *= -1
        elif op == 'Z_POW':
            a = int(t[1][1:])
            psi = psi.copy()
            psi[((idx >> a) & 1) == 1] *= np.exp(2j * np.pi * float(t[2]))
        elif op == 'HMR':
            raise ValueError('HMR 要用 expand_hmr 先展开成等价酉')
        else:
            raise ValueError('未实现 ' + op)
    return psi


def expand_hmr(lines, fix=True):
    """把 HMR 换成等价酉。临时位的 Toffoli 由最近的未配对 CCX 提供。"""
    out, made, skip_bit = [], {}, None
    for ln in lines:
        t = ln.split()
        if skip_bit is not None:
            # 吞掉紧跟其后的经典前馈门（它和测量一起等价于反算）
            if len(t) >= 4 and t[-2] == 'if' and t[-1] == skip_bit:
                skip_bit = None
                continue
            skip_bit = None
        if t[0] != 'HMR':
            if t[0] == 'CCX':
                made[t[3]] = (t[1], t[2])
            out.append(ln)
            continue
        q = t[1]
        if q not in made:
            raise ValueError('HMR ' + q + ' 找不到它是由哪个 CCX 造的')
        c1, c2 = made.pop(q)
        if fix:
            out.append('TOF ' + c1 + ' ' + c2 + ' ' + q)
            skip_bit = t[2]
        else:
            out.append('CZ ' + c1 + ' ' + c2)
    return out


def overlap(a, b):
    """两个态的内积，取模长，衡量一致程度。"""
    n = np.vdot(b, a)
    return abs(n), np.angle(n)
