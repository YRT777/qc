"""贪心稀疏分解：v 能否用 ≤K 项 {1,q_i,q_i&q_j,q_i&q_j&q_k} 精确表示。"""
import sys, itertools, time
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/gg.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/gg.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
NQ=36; N=800; K=40
XS=np.random.default_rng(41).integers(1,3133453,N)
def st(stop):
    L.write_kmx('/tmp/ggb.kmx', h, ops[:stop])
    cc=km.Circuit.from_file('/tmp/ggb.kmx', format='kmx')
    b=to_bits(np.array(XS,dtype=np.uint64))
    sim=km.Simulator(batch_size=N, debug_print=False, counting_operations=True, seed=999)
    sim.clear_for_shot()
    for q in range(b.shape[0]): sim.write_across_shots(km.q(q), b[q])
    sim.do(cc)
    return np.stack([sim.read_across_shots(km.q(q)).astype(np.uint8) for q in range(NQ)])
def to_int(m): return int(''.join('1' if x else '0' for x in m[::-1]), 2)
names=[('1',)]+[(q,) for q in range(NQ)]+list(itertools.combinations(range(NQ),2))
def basis_of(W):
    out=[]
    for nm in names:
        if nm==('1',): m=np.ones(N,dtype=bool)
        elif len(nm)==1: m=W[nm[0]].astype(bool)
        else: m=W[nm[0]].astype(bool)&W[nm[1]].astype(bool)
        out.append(to_int(m))
    return out
def greedy(tgt, basis):
    r=tgt; picked=[]
    for _ in range(K):
        if r==0: break
        best=None
        for k,vec in enumerate(basis):
            d=bin(r^vec).count('1')
            if best is None or d<best[0]: best=(d,k)
        r^=basis[best[1]]; picked.append(names[best[1]])
        if r==0: return picked
    return None
bits=[1408,606,650,694,738,782,826,870,914,958]
hpos={}; hq={}
for i,o in enumerate(ops):
    if o[0]=='HMR' and o[2] in bits and o[2] not in hpos: hpos[o[2]]=i; hq[o[2]]=o[1][0]
vit={b:to_int(st(hpos[b])[hq[b]].astype(bool)) for b in bits}
t0=time.time(); found=[]
for t in range(20000, len(ops), 200):
    W=st(t); B=basis_of(W)
    for b,vi in vit.items():
        if t<=hpos[b]: continue
        g=greedy(vi,B)
        if g: found.append((t,b,g)); print(f'  稀疏命中 t={t} b{b} {len(g)} 项: {g}', flush=True)
print(f'\n贪心稀疏扫描完成（{time.time()-t0:.0f}s），命中 {len(found)}')
