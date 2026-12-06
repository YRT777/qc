import sys
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import evaluate
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/c20.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/c20.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
xs=np.random.default_rng(9).integers(1,3133453,20000).tolist()
def run(keep):
    L.write_kmx('/tmp/c20b.kmx', h, keep)
    cc=km.Circuit.from_file('/tmp/c20b.kmx', format='kmx')
    return evaluate(cc,xs)
ok0,ph0=run(ops)
print('基准 x 复原', int((ok0==np.array(xs)).sum()), '/', len(xs))
for t in [1408,606]:
    keep=[o for o in ops if o[3]!=t]
    ok,ph=run(keep)
    d=np.abs(((ph0-ph)+0.5)%1.0-0.5)
    print(f'  删 {t}: x复原 {int((ok==np.array(xs)).sum())}/{len(xs)}；相位差非零 {int((d>1e-9).sum())} 个，最大 {d.max():.4f}')
