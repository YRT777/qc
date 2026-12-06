"""量基线与被删版的「每 shot 执行 Toffoli 均值」。"""
import sys
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/ec.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/ec.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
def mk(keep,path):
    L.write_kmx(path,h,keep); return km.Circuit.from_file(path, format='kmx')
def mean_tof(circ, seed=5, n=200000):
    xs=np.arange(1,n+1,dtype=np.uint64)
    sim=km.Simulator(batch_size=n, debug_print=False, counting_operations=True, seed=seed)
    sim.clear_for_shot()
    b=to_bits(xs)
    for i in range(b.shape[0]): sim.write_across_shots(km.q(i), b[i])
    sim.do(circ)
    st=sim.operation_statistics()
    return st
for tag,keep in (('基线',ops), ('删1408',[o for o in ops if o[3]!=1408])):
    st=mk(keep,f'/tmp/ec_{tag}.kmx').operation_statistics()
    d=dict(st) if not isinstance(st,dict) else st
    print(tag, 'CCX 静态', d.get('CCX'))
