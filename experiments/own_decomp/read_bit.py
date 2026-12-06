"""读经典位 b1408 在多少 shot 里为 1。"""
import sys
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
from fast_eval import to_bits
c=km.Circuit.from_file('/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb', format='kmb')
n=20000
xs=np.arange(1,n+1,dtype=np.uint64)
for seed in (5,11):
    sim=km.Simulator(batch_size=n, debug_print=False, counting_operations=True, seed=seed)
    sim.clear_for_shot()
    b=to_bits(xs)
    for i in range(b.shape[0]): sim.write_across_shots(km.q(i), b[i])
    sim.do(c)
    try:
        v=sim.read_across_shots(km.b(1408))
        print(f'seed {seed}: b1408 为 1 的 shot {int(np.sum(v))}/{n}')
    except Exception as e:
        print('读经典位失败:', type(e).__name__, str(e)[:80])
