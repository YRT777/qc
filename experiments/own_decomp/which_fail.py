"""全量：算每个 x 的相位，对 1/sqrt(x)，列出失败集合。用验证器种子。"""
import sys, hashlib
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
from fast_eval import to_bits

def seed_of(path):
    h=hashlib.sha256(open(path,'rb').read()).hexdigest()
    return int(h,16)

def phases(path, chunk=400000):
    c=km.Circuit.from_file(path, format='kmb'); s0=seed_of(path)
    out=np.empty(3133452)
    for s in range(1,3133453,chunk):
        e=min(s+chunk,3133453); xs=np.arange(s,e,dtype=np.uint64); n=len(xs)
        sim=km.Simulator(batch_size=n, debug_print=False, counting_operations=True, seed=s0)
        sim.clear_for_shot()
        b=to_bits(xs)
        for i in range(b.shape[0]): sim.write_across_shots(km.q(i), b[i])
        sim.do(c)
        out[s-1:e-1]=[float(sim.read_shot_phase(i)) for i in range(n)]
    return out

p=sys.argv[1]
ph=phases(p)
xs=np.arange(1,3133453,dtype=np.float64)
tgt=(1.0/np.sqrt(xs))%1.0
d=np.abs(((ph-tgt)+0.5)%1.0-0.5)
tol=2.0**-24/np.sqrt(xs)
bad=np.flatnonzero(d>tol)
print(f'{p}: 失败 {len(bad)} / 3133452')
if len(bad):
    b=bad+1
    print('前 12 个:', b[:12].tolist())
    print('差值分布:', dict(zip(*[x.tolist() for x in np.unique(np.round(d[bad],3), return_counts=True)])))
    np.save('/tmp/badx.npy', b)
