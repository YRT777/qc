"""找一个三阶项 τ，使 v⊕τ 落在二阶张成空间里。"""
import sys, itertools, time
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/o1.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/o1.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
NQ=36; N=600
XS=np.random.default_rng(41).integers(1,3133453,N)
def st(stop):
    L.write_kmx('/tmp/o1b.kmx', h, ops[:stop])
    cc=km.Circuit.from_file('/tmp/o1b.kmx', format='kmx')
    b=to_bits(np.array(XS,dtype=np.uint64))
    sim=km.Simulator(batch_size=N, debug_print=False, counting_operations=True, seed=999)
    sim.clear_for_shot()
    for q in range(b.shape[0]): sim.write_across_shots(km.q(q), b[q])
    sim.do(cc)
    return np.stack([sim.read_across_shots(km.q(q)).astype(np.uint8) for q in range(NQ)])
def to_int(m): return int(''.join('1' if x else '0' for x in m[::-1]), 2)
D2=[('1',)]+[(q,) for q in range(NQ)]+list(itertools.combinations(range(NQ),2))
D3=list(itertools.combinations(range(NQ),3))
def vecs(W,names):
    out=[]
    for nm in names:
        if nm==('1',): m=np.ones(N,dtype=bool)
        elif len(nm)==1: m=W[nm[0]].astype(bool)
        elif len(nm)==2: m=W[nm[0]].astype(bool)&W[nm[1]].astype(bool)
        else: m=W[nm[0]].astype(bool)&W[nm[1]].astype(bool)&W[nm[2]].astype(bool)
        out.append(to_int(m))
    return out
def pivots(basis):
    piv={}
    for k,vec in enumerate(basis):
        x=vec; cb=1<<k
        while x:
            t=x.bit_length()-1
            if t in piv: px,pc=piv[t]; x^=px; cb^=pc
            else: piv[t]=(x,cb); break
    return piv
def reduce(x,piv):
    cb=0
    while x:
        t=x.bit_length()-1
        if t in piv: px,pc=piv[t]; x^=px; cb^=pc
        else: return None,None
    return x,cb
bits=[1408,606,650,694,738,782,826,870,914,958]
hpos={}; hq={}
for i,o in enumerate(ops):
    if o[0]=='HMR' and o[2] in bits and o[2] not in hpos: hpos[o[2]]=i; hq[o[2]]=o[1][0]
vit={b:to_int(st(hpos[b])[hq[b]].astype(bool)) for b in bits}
t0=time.time(); found=[]
for t in range(24800, len(ops), 400):
    W=st(t); B2=vecs(W,D2); V3=vecs(W,D3); P=pivots(B2)
    for b,vi in vit.items():
        if t<=hpos[b]: continue
        for k,tau in enumerate(V3):
            r=vi^tau
            if r==0:
                found.append((t,b,[D3[k]],[])); print(f'  命中(0 CCZ+1项) t={t} b{b}', flush=True); break
            if P:
                rest,cb=reduce(r,P)
                if rest==0:
                    terms3=[D3[k]]; terms2=[D2[i] for i in range(len(D2)) if (cb>>i)&1]
                    found.append((t,b,terms3,terms2))
                    print(f'  命中 t={t} b{b} 1 个 CCZ + {len(terms2)} 个免费项', flush=True); break
print(f'\n扫描完成（{time.time()-t0:.0f}s），命中 {len(found)}')
for f in found[:5]: print('  ', f[0], 'b'+str(f[1]), f[2], f[3][:5])
