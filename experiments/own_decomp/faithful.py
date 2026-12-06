"""忠实评估器：种子按验证器公式派生。"""
import sys, hashlib
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
from fast_eval import to_bits

def seed_of(path, salt='notebook-verification'):
    h=hashlib.sha256(open(path,'rb').read()).hexdigest()
    return int(hashlib.sha256(f'{h}{salt}'.encode()).hexdigest(),16) if salt else int(h,16)

def cost(path, n=200000, salt='notebook-verification'):
    s0=seed_of(path, salt)
    c=km.Circuit.from_file(path, format='kmb')
    tot=0.0; cnt=0
    for st in range(1, n+1, 50000):
        e=min(st+50000, n+1); xs=np.arange(st,e,dtype=np.uint64); m=len(xs)
        sim=km.Simulator(batch_size=m, debug_print=False, counting_operations=True, seed=s0)
        sim.clear_for_shot()
        b=to_bits(xs)
        for i in range(b.shape[0]): sim.write_across_shots(km.q(i), b[i])
        sim.do(c)
        d=dict(sim.operation_statistics())
        tot += d.get('CCX',0); cnt += m
    return tot/cnt

if __name__=='__main__':
    for p in sys.argv[1:]:
        print(f'{p}: CCX/shot ≈ {cost(p):.2f}')
