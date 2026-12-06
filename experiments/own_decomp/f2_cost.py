"""带成本的三阶贪心：只对 b1408，看最少要几个 CCZ。"""
import sys, itertools, time
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/fc2.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/fc2.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
NQ=36; N=600; K=120
XS=np.random.default_rng(41).integers(1,3133453,N)
def st(stop):
    L.write_kmx('/tmp/fc2b.kmx', h, ops[:stop])
    cc=km.Circuit.from_file('/tmp/fc2b.kmx', format='kmx')
    b=to_bits(np.array(XS,dtype=np.uint64))
    sim=km.Simulator(batch_size=N, debug_print=False, counting_operations=True, seed=999)
    sim.clear_for_shot()
    for q in range(b.shape[0]): sim.write_across_shots(km.q(q), b[q])
    sim.do(cc)
    return np.stack([sim.read_across_shots(km.q(q)).astype(np.uint8) for q in range(NQ)])
def to_int(m): return int(''.join('1' if x else '0' for x in m[::-1]), 2)
names=[('1',)]+[(q,) for q in range(NQ)]+list(itertools.combinations(range(NQ),2))+list(itertools.combinations(range(NQ),3))
def basis_of(W):
    out=[]
    for nm in names:
        if nm==('1',): m=np.ones(N,dtype=bool)
        elif len(nm)==1: m=W[nm[0]].astype(bool)
        elif len(nm)==2: m=W[nm[0]].astype(bool)&W[nm[1]].astype(bool)
        else: m=W[nm[0]].astype(bool)&W[nm[1]].astype(bool)&W[nm[2]].astype(bool)
        out.append(to_int(m))
    return out
bit=1408
hpos=[i for i,o in enumerate(ops) if o[0]=='HMR' and o[2]==bit][0]
hq=[o[1][0] for o in ops if o[0]=='HMR' and o[2]==bit][0]
vi=to_int(st(hpos)[hq].astype(bool))
BAG=[(t,basis_of(st(t))) for t in range(24600,len(ops),200)]
print(f'时刻 {len(BAG)} 个')
r=vi; picked=[]; ccz=0
for step in range(K):
    if r==0: break
    best=None
    for t,B in BAG:
        for k,vec in enumerate(B):
            d=bin(r^vec).count('1')
            if best is None or d<best[0]: best=(d,t,k)
    d,t,k=best
    if d>=bin(r).count('1'): break
    r^=dict(BAG)[t][k]; picked.append((t,names[k]))
    if len(names[k])==3: ccz+=1
    if step%20==19: print(f'  {step+1} 项后残差 {bin(r).count("1")}, CCZ {ccz}', flush=True)
print(f'\n结果：{len(picked)} 项，其中 CCZ {ccz} 个；残差 {bin(r).count("1")}/{N}')
print('前 8 项:', picked[:8])
