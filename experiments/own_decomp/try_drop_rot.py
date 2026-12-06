"""用线性模型判：删掉第 k 个旋转后是否仍在容差内。"""
import sys, math
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'experiments/own_decomp')
d=np.load('/tmp/mat.npz')
M=d['M'].astype(np.float64); XS=d['XS'].astype(np.int64); ang=d['ang']; ops=d['ops']; qs=d['q']
ph=(ang[:,None]*M).sum(axis=0)                 # 线性模型的相位（圈）
tgt=np.array([math.isqrt((1<<130)//int(x)) for x in XS])
target=((tgt+1)>>1)/2**64
tol=np.minimum(tgt>>25, 1<<63)/2**64
err=np.abs(((ph-target)+0.5)%1.0-0.5)
print(f'线性模型：最大误差/容差 = {(err/tol).max():.4f}')
print(f'样本 {len(XS)}，当前超容差 {int((err>tol).sum())}')
print()
rows=[]
for k in range(len(ang)):
    ph2=ph-ang[k]*M[k]
    e2=np.abs(((ph2-target)+0.5)%1.0-0.5)
    ratio=(e2/tol).max()
    rows.append((ratio, k, int(ops[k]), float(ang[k]), int((e2>tol).sum())))
rows.sort()
print('删单个旋转后的最大 误差/容差（越小越好，<1 才可行）:')
for r in rows[:8]:
    print(f'  k={r[1]:2d} op={r[2]:6d} angle={r[3]:+.6f} 比值 {r[0]:.4f} 超容差 {r[4]}')
