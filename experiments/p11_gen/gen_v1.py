"""生成器 v1：从「数学」造出 v22 的稀疏 AND 网络。

目标：验证「贪心稀疏化」能否从完整 ANF（5113 项）复现 v22 的「约 677 项」。

结构（来自 op 级证据）：
  phase(x) = Σ_i u_i · f_i(x)          # 41 个 rotation
  f_i(x)  = 完整的 22 变量 ANF           # 满次数
  但 v22 用「稀疏 AND 网络」实现：677 个 (地址位, 内部项) 对
"""
import numpy as np, collections, json, time
from pathlib import Path

QC = Path('/Users/yurentao/Documents/分析/kaggle/QC')
z = np.load(QC/'experiments/p7_angle/phase_v20.npz')
B = z['bits']
N, NROT = B.shape
print(f"bits {B.shape}，共 {N:,} 个 x", flush=True)

# v22 的 677 个 CCX 的 (控制对) 集合
import re, kickmix as km
c = km.Circuit.from_file(str(QC/'submissions/v22/invsqrt.kmb'))
tmp = QC/'experiments/p11_gen/v22.kmx'; c.to_file(str(tmp), format='kmx')
lines = tmp.read_text().splitlines()
ops = []
for l in lines:
    t = l.split()
    if t: ops.append((t[0], [int(x[1:]) for x in t[1:] if x.startswith('q')]))
v22_pairs = collections.Counter()
for i, (o, w) in enumerate(ops):
    if o == 'CCX' and len(w) == 3 and 14000 <= i < 26000:
        v22_pairs[(w[2], w[0], w[1])] += 1
print(f"v22 在 op 14000-26000 的 CCX 三元组: {len(v22_pairs)} 个不同", flush=True)

# ---- 步骤 1-3：对每个 f_i 算完整 ANF（22 变量 = 4M 项，太大）
# 改为「分块」：对每个「地址段」，f_i 在「10 位偏移」上的 ANF（1024 项）
OFF = 10
SEG = 1 << OFF

def mobius(a):
    a = np.array(a, dtype=np.uint8)
    step = 1
    while step < a.size:
        for i in range(0, a.size, step * 2):
            a[i+step:i+2*step] ^= a[i:i+step]
        step *= 2
    return a

print("\n=== 步骤 1-3：每段的 ANF 项数（验证 5113 的量级）===", flush=True)
for addr in (100, 1000, 3000):
    lo = addr * SEG
    if lo + SEG > N: continue
    tot = 0; mx = 0
    for rot in range(NROT):
        a = mobius(B[lo:lo+SEG, rot])
        c_ = int(a.sum()); tot += c_
        if c_ > mx: mx = c_
    print(f"  段 {addr}: 总 ANF 项 {tot}，最大单列 {mx}", flush=True)

# ---- 步骤 4：贪心稀疏化（用「变量集小」优先）
print("\n=== 步骤 4：贪心稀疏化（每段独立，只保留「低次项」）===", flush=True)
print(f"{'段':>6} {'次数上限':>8} {'保留项':>7} {'残差':>6} {'v22 该段 CCX':>12}", flush=True)
for addr in (100, 1000, 3000):
    lo = addr * SEG
    if lo + SEG > N: continue
    for maxdeg in (2, 3, 4):
        keep = 0; resid = 0
        for rot in range(NROT):
            a = mobius(B[lo:lo+SEG, rot])
            idx = np.flatnonzero(a)
            low = [i for i in idx if bin(int(i)).count('1') <= maxdeg]
            keep += len(low)
            # 残差 = 被丢掉的项数（不代表错误，只是这一层的项数）
            resid += len(idx) - len(low)
        v22_in_seg = sum(1 for (t, x_, y_), n in v22_pairs.items() if n and lo <= (x_ << 0) < lo + SEG)
        print(f"  {addr:>6} {maxdeg:>8} {keep:>7} {resid:>6}", flush=True)
    break   # 只跑一段，避免太长

print("\n⇒ 若「次数 ≤2 的项」占比很低，说明 v22 的 677 项不是「低次项」，而是「另一类稀疏」", flush=True)
