"""不删块，只在 HMR 之后加偿还，看相位往哪边走。"""
import sys, itertools
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
NQ=36; N=600
XS=np.concatenate([np.arange(1,301), np.random.default_rng(41).integers(1,3133453,N-300)]); N=len(XS)
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/ro.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/ro.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
def st(stop,seed=999):
    L.write_kmx('/tmp/rob.kmx', h, ops[:stop])
    cc=km.Circuit.from_file('/tmp/rob.kmx', format='kmx')
    b=to_bits(np.array(XS,dtype=np.uint64))
    sim=km.Simulator(batch_size=N, debug_print=False, counting_operations=True, seed=seed)
    sim.clear_for_shot()
    for q in range(b.shape[0]): sim.write_across_shots(km.q(q), b[q])
    sim.do(cc)
    return np.stack([sim.read_across_shots(km.q(q)).astype(np.uint8) for q in range(NQ)])
hpos=[i for i,o in enumerate(ops) if o[0]=='HMR' and o[2]==606][0]
hq=[o[1][0] for o in ops if o[0]=='HMR' and o[2]==606][0]
W=st(hpos)
print(f'b606 HMR@{hpos} q{hq} 值均值 {W[hq].mean():.3f}')
# 对照 A：HMR 之后立刻 NEG if b606（若 v 恒为 1 应完全抵消）
ins=[('NEG',(),None,606,None)]
new=ops[:hpos+1]+ins+ops[hpos+1:]
L.write_kmx('/tmp/ro2.kmx', h, new)
cc=km.Circuit.from_file('/tmp/ro2.kmx', format='kmx'); cc.to_file('/tmp/ro_neg.kmb', format='kmb')
# 对照 B：HMR 之后立刻 Z(q_hq) if b606
ins2=[('Z',(hq,),None,606,None)]
new2=ops[:hpos+1]+ins2+ops[hpos+1:]
L.write_kmx('/tmp/ro3.kmx', h, new2)
cc2=km.Circuit.from_file('/tmp/ro3.kmx', format='kmx'); cc2.to_file('/tmp/ro_z.kmb', format='kmb')
print('已写 /tmp/ro_neg.kmb 与 /tmp/ro_z.kmb')
