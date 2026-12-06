"""全量算每 shot 执行的 CCX 均值（基线 vs 删窗口）。"""
import sys
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/mc.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/mc.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
def mk(keep,path):
    L.write_kmx(path,h,keep); return km.Circuit.from_file(path, format='kmx')
def mean_exec(circ, seed=5, chunk=400000):
    tot=0.0; cnt=0
    for s in range(1,3133453,chunk):
        e=min(s+chunk,3133453); xs=np.arange(s,e,dtype=np.uint64); n=len(xs)
        sim=km.Simulator(batch_size=n, debug_print=False, counting_operations=True, seed=seed)
        sim.clear_for_shot()
        b=to_bits(xs)
        for i in range(b.shape[0]): sim.write_across_shots(km.q(i), b[i])
        sim.do(circ)
        st=dict(sim.operation_statistics())
        tot += st.get('CCX',0)*n; cnt += n
    return tot/cnt
b=mean_exec(mk(ops,'/tmp/mc_b.kmx'))
print(f'基线 每 shot 执行 CCX 均值 {b:.3f}')
t=[1408,606,650,694,738,782,826,870,914,958]
v=mean_exec(mk([o for o in ops if o[3] not in t],'/tmp/mc_c.kmx'))
print(f'全删十个 均值 {v:.3f}  ⇒ 省 {b-v:.3f} 个 Toffoli')
