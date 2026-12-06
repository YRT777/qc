"""自造：HMR 测量 + 条件相位。验证「按经典位条件施加相位」这条机制。"""
import numpy as np

def run(nq, lines, start=0):
    """支持的算子：X / CX / CCX / HMR / Z_POW(可带 if bK)。经典位单独记账。"""
    dim = 1 << nq
    psi = np.zeros(dim, dtype=complex); psi[start] = 1.0
    bits = {}                      # 经典位寄存器
    idx = np.arange(dim)
    for ln in lines:
        t = ln.split(); op = t[0]
        if op == 'X':
            q = int(t[1][1:]); psi = psi[idx ^ (1 << q)]
        elif op == 'CX':
            a, b = int(t[1][1:]), int(t[2][1:])
            sel = idx[(idx >> a) & 1 == 1]
            out = psi.copy(); out[sel ^ (1 << b)] = psi[sel]; psi = out
        elif op == 'HMR':
            # 退相干测量：把 q 投影到 0/1，记到经典位
            q = int(t[1][1:]); k = int(t[2][1:])
            p1 = float(np.sum(np.abs(psi[idx[(idx >> q) & 1 == 1]])**2))
            if p1 > 1 - 1e-12:
                bits[k] = 1
                # 投影到 q=1 分支
                mask = (idx >> q) & 1 == 1
                psi = np.where(mask, psi, 0)
                psi = psi / np.linalg.norm(psi)
            else:
                bits[k] = 0
                mask = (idx >> q) & 1 == 0
                psi = np.where(mask, psi, 0)
                psi = psi / np.linalg.norm(psi)
        elif op == 'Z_POW':
            q = int(t[1][1:]); a = float(t[2])
            cond = t[4][1:] if len(t) > 4 and t[3] == 'if' else None
            if cond is not None and bits.get(int(cond), 0) == 0:
                continue
            psi[idx[(idx >> q) & 1 == 1]] *= np.exp(2j*np.pi*a)
        else:
            raise ValueError(op)
    return psi, bits

if __name__ == '__main__':
    # 若 q0=1，则给 q1 加相位 0.25；否则不加
    lines = ['HMR q0 b0', 'Z_POW q1 0.25 if b0']
    for q0 in (0, 1):
        psi, bits = run(2, lines, start=3 if q0 else 2)   # |q0,q1=1>
        st = 3 if q0 else 2
        ph = (np.angle(psi[st]) / (2*np.pi)) % 1.0
        want = 0.25 if q0 else 0.0
        print(f'q0={q0}: b0={bits[0]}, 相位 {ph:.6f}  期望 {want:.6f}  {"对" if abs(ph-want)<1e-12 else "错"}')
