"""全量 313 万输入对照：删窗口前后相位与 x 复原。"""
import sys, time
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/fe.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/fe.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
def mk(keep,path):
    L.write_kmx(path,h,keep); return km.Circuit.from_file(path, format='kmx')
def full(circ, seed=5, chunk=200000):
    ph=np.empty(3133452); bad=0
    for s in range(1,3133453,chunk):
        e=min(s+chunk,3133453); xs=np.arange(s,e,dtype=np.uint64); n=len(xs)
        sim=km.Simulator(batch_size=n, debug_print=False, counting_operations=True, seed=seed)
        sim.clear_for_shot()
        b=to_bits(xs)
        for i in range(b.shape[0]): sim.write_across_shots(km.q(i), b[i])
        sim.do(circ)
        back=np.zeros(n,dtype=np.int64)
        for i in range(b.shape[0]): back |= sim.read_across_shots(km.q(i)).astype(np.int64)<<i
        bad += int((back!=xs.astype(np.int64)).sum())
        ph[s-1:e-1]=[float(sim.read_shot_phase(i)) for i in range(n)]
    return ph, bad
t0=time.time()
p0,bad0=full(mk(ops,'/tmp/fe_b.kmx'))
print(f'基准: 全量耗时 {time.time()-t0:.1f}s，x 未复原 {bad0}')
t0=time.time()
p1,bad1=full(mk([o for o in ops if o[3]!=1408],'/tmp/fe_c.kmx'))
print(f'删1408: 全量耗时 {time.time()-t0:.1f}s，x 未复原 {bad1}')
d=np.abs(((p0-p1)+0.5)%1.0-0.5)
print(f'相位不同: {int((d>1e-9).sum())} / 3133452；最大差 {d.max():.6f}')
