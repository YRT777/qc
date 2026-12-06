"""量删窗口后的相位差：值分布、与 x 的关系、省多少 Toffoli。"""
import sys
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import evaluate
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/pg.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/pg.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
xs=np.random.default_rng(3).integers(1,3133453,512).tolist()

def run(keep):
    L.write_kmx('/tmp/pg2.kmx', h, keep)
    cc=km.Circuit.from_file('/tmp/pg2.kmx', format='kmx')
    st=dict(cc.operation_statistics())
    back,ph=evaluate(cc,xs)
    return int((back==np.array(xs)).sum()), np.array(ph), st.get('CCX',0)

ok0,ph0,ccx0=run(ops)
print(f'基准 CCX={ccx0}')
for t in [1408,606,650,694,738,782,826,870,914,958]:
    keep=[o for o in ops if o[3]!=t]
    ok,ph,ccx=run(keep)
    if ok!=len(xs): print(f'  {t}: x 破坏 {ok}/{len(xs)}'); continue
    d=((ph0-ph)+0.5)%1.0-0.5
    u,cnt=np.unique(np.round(d,6), return_counts=True)
    print(f'  {t}: CCX {ccx0}→{ccx}（省 {ccx0-ccx}）；相位差取值 {dict(zip(u.tolist(),cnt.tolist()))}')
