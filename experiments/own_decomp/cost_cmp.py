"""算每 shot 执行 CCX 均值：基线 vs 删块版。"""
import sys
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
from fast_eval import to_bits
def cost(path, n=100000, seed=5):
    c=km.Circuit.from_file(path, format='kmb')
    tot=0.0; cnt=0
    for s in range(1, n+1, 50000):
        e=min(s+50000, n+1); xs=np.arange(s,e,dtype=np.uint64); m=len(xs)
        sim=km.Simulator(batch_size=m, debug_print=False, counting_operations=True, seed=seed)
        sim.clear_for_shot()
        b=to_bits(xs)
        for i in range(b.shape[0]): sim.write_across_shots(km.q(i), b[i])
        sim.do(c)
        d=dict(sim.operation_statistics())
        tot += d.get('CCX',0); cnt += m
    return tot/cnt
b=cost('/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb')
a=cost('/tmp/cut_all.kmb')
print(f'基线 {b:.2f} CCX/shot')
print(f'删块 {a:.2f} CCX/shot')
print(f'省 {b-a:.2f}')
