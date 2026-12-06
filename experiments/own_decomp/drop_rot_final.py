"""标定 + 逐个判旋转可删性。"""
import sys, math
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
from fast_eval import to_bits, evaluate

d=np.load('/tmp/mat.npz')
M=d['M'].astype(np.float64); XS=d['XS'].astype(np.int64); ang=d['ang']; ops=d['ops']

# 实测相位（整圈）
c=km.Circuit.from_file('/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb', format='kmb')
_, ph_half=evaluate(c, XS.tolist())
actual=ph_half/2.0          # read_shot_phase 是半圈

rs=np.array([math.isqrt((1<<130)//int(x)) for x in XS])
target=((rs+1)>>1)/2**64
tol=np.minimum(rs>>25, 1<<63)/2**64
e0=np.abs(((actual-target)+0.5)%1.0-0.5)
print(f'基线：最大 误差/容差 = {(e0/tol).max():.4f}，超容差 {int((e0>tol).sum())}')

# 标定线性模型的约定：对每个 k 试 +/- 两种符号，看能否让某处误差变小
print('\n各旋转的残差与删除后的误差比值（取最小符号约定）:')
rows=[]
for k in range(len(ang)):
    frac=ang[k]%2.0                      # 折算到 [0,2) 圈
    delta=frac if frac<=1 else frac-2.0  # [-1,1] 圈
    best=None
    for sgn in (-1,1):
        e2=np.abs(((actual-sgn*delta*M[k]-target)+0.5)%1.0-0.5)
        r=(e2/tol).max()
        if best is None or r<best[0]: best=(r,sgn,int((e2>tol).sum()))
    rows.append((best[0], k, int(ops[k]), delta, best[1], best[2]))
rows.sort()
for r in rows[:6]:
    print(f'  k={r[1]:2d} op={r[2]:6d} 残差 {r[3]:+.3e} 圈  删后 误差/容差 {r[0]:.3e} 超容差 {r[5]}')
print('\n结论：能删（比值<1）的旋转数 =', sum(1 for r in rows if r[0]<1))
