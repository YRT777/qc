"""找与转录无关的线：多个种子下值一致的。"""
import sys
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
NQ=36; N=400
XS=np.random.default_rng(41).integers(1,3133453,N)
def st(ops,h,stop,seed):
    L.write_kmx('/tmp/sw3.kmx', h, ops[:stop])
    cc=km.Circuit.from_file('/tmp/sw3.kmx', format='kmx')
    b=to_bits(np.array(XS,dtype=np.uint64))
    sim=km.Simulator(batch_size=N, debug_print=False, counting_operations=True, seed=seed)
    sim.clear_for_shot()
    for q in range(b.shape[0]): sim.write_across_shots(km.q(q), b[q])
    sim.do(cc)
    return np.stack([sim.read_across_shots(km.q(q)).astype(np.uint8) for q in range(NQ)])
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/sw.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/sw.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
for stop in (26593, 28400, 35000):
    Ws=[st(ops,h,stop,s) for s in (1,2,3)]
    stable=[q for q in range(NQ) if all(np.array_equal(Ws[0][q],Ws[i][q]) for i in (1,2))]
    print(f'op {stop}: 与转录无关的线 {len(stable)} 根 {stable}')
