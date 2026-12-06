import sys
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import evaluate
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/ms.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/ms.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
XS=np.random.default_rng(21).integers(1,3133453,2000).tolist()
def mk(keep,path):
    L.write_kmx(path, h, keep); return km.Circuit.from_file(path, format='kmx')
base=mk(ops,'/tmp/ms_b.kmx'); cut=mk([o for o in ops if o[3]!=1408],'/tmp/ms_c.kmx')
worst=0.0; badx=0
for seed in range(8):
    _,p0=evaluate(base,XS,seed=seed)
    bk,p1=evaluate(cut,XS,seed=seed)
    d=np.abs(((p0-p1)+0.5)%1.0-0.5)
    n=int((d>1e-9).sum()); worst=max(worst,d.max())
    badx+=n
    print(f'  seed {seed}: 相位不同 {n:4d}/{len(XS)}  最大差 {d.max():.4f}  x复原 {int((bk==np.array(XS)).sum())}')
print(f'\n总不同样本 {badx}，全局最大差 {worst:.4f}')
