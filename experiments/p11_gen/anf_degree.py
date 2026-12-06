"""测 v22 的 f_i 在「10 位偏移」上的真实 ANF：次数分布 + 项数。"""
import numpy as np, collections
z = np.load('/Users/yurentao/Documents/分析/kaggle/QC/experiments/p7_angle/phase_v20.npz')
B = z['bits']
N = B.shape[0]
OFF_BITS = 10
SEG = 1 << OFF_BITS

def mobius(vals):
    """就地 Möbius 变换，返回 ANF 系数（长度 2^n）。"""
    a = np.array(vals, dtype=np.uint8)
    n = a.size
    step = 1
    while step < n:
        for i in range(0, n, step * 2):
            a[i + step:i + 2 * step] ^= a[i:i + step]
        step *= 2
    return a

def degree(anf):
    idx = np.flatnonzero(anf)
    if len(idx) == 0: return 0, 0
    return max(bin(int(i)).count('1') for i in idx), len(idx)

print(f"{'rotation':>8} {'可(段)':>7} {'最大次数':>8} {'平均项数':>9} {'样例段项数':>10}", flush=True)
for rot in range(B.shape[1]):
    degs = []; counts = []
    sample = None
    okseg = 0
    for addr in (100, 500, 1000, 2000, 3000):
        lo = addr * SEG
        if lo + SEG > N: continue
        vals = B[lo:lo+SEG, rot].astype(np.uint8)
        a = mobius(vals)
        d, c = degree(a)
        degs.append(d); counts.append(c); okseg += 1
        if sample is None: sample = c
    if not degs: continue
    print(f"  {rot:>6} {okseg:>7} {max(degs):>8} {sum(counts)/len(counts):>9.0f} {sample:>10}", flush=True)
