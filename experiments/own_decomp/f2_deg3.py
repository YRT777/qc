"""三阶 F2：v 是否可写成 {1, q_i, q_i&q_j, q_i&q_j&q_k} 的组合。"""
import sys, itertools, time
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/g3.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/g3.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
NQ=36; N=800
XS=np.random.default_rng(41).integers(1,3133453,N)
def st(stop):
    L.write_kmx('/tmp/g3b.kmx', h, ops[:stop])
    cc=km.Circuit.from_file('/tmp/g3b.kmx', format='kmx')
    b=to_bits(np.array(XS,dtype=np.uint64))
    sim=km.Simulator(batch_size=N, debug_print=False, counting_operations=True, seed=999)
    sim.clear_for_shot()
    for q in range(b.shape[0]): sim.write_across_shots(km.q(q), b[q])
    sim.do(cc)
    return np.stack([sim.read_across_shots(km.q(q)).astype(np.uint8) for q in range(NQ)])
def to_int(m): return int(''.join('1' if x else '0' for x in m[::-1]), 2)
names=[('1',)]+[(q,) for q in range(NQ)]+list(itertools.combinations(range(NQ),2))+list(itertools.combinations(range(NQ),3))
print('基数量', len(names))
def solve(tgt,W):
    basis=[]
    for nm in names:
        if nm==('1',): m=np.ones(N,dtype=bool)
        elif len(nm)==1: m=W[nm[0]].astype(bool)
        elif len(nm)==2: m=W[nm[0]].astype(bool)&W[nm[1]].astype(bool)
        else: m=W[nm[0]].astype(bool)&W[nm[1]].astype(bool)&W[nm[2]].astype(bool)
        basis.append(to_int(m))
    piv={}
    for k,vec in enumerate(basis):
        x=vec; cb=1<<k
        while x:
            t=x.bit_length()-1
            if t in piv: px,pc=piv[t]; x^=px; cb^=pc
            else: piv[t]=(x,cb); break
    x=tgt; cb=0
    while x:
        t=x.bit_length()-1
        if t in piv: px,pc=piv[t]; x^=px; cb^=pc
        else: return None
    return [names[k] for k in range(len(names)) if (cb>>k)&1]
bits=[1408,606,650,694,738,782,826,870,914,958]
hpos={}; hq={}
for i,o in enumerate(ops):
    if o[0]=='HMR' and o[2] in bits and o[2] not in hpos: hpos[o[2]]=i; hq[o[2]]=o[1][0]
vit={b:to_int(st(hpos[b])[hq[b]].astype(bool)) for b in bits}
t0=time.time(); hits=0
for t in range(20000, len(ops), 600):
    W=st(t)
    for b,vi in vit.items():
        if t<=hpos[b]: continue
        s=solve(vi,W)
        if s is not None:
            hits+=1; print(f'  命中 t={t} b{b} 项数 {len(s)} {s[:3]}', flush=True)
print(f'三阶扫描完成（{time.time()-t0:.0f}s），命中 {hits}')
