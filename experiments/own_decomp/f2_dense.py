"""密集时刻网格：每 300 op 取一次线状态，十个块共用，做二次型求解。"""
import sys, itertools, time
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/fd.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/fd.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
NQ=36; N=1000
XS=np.random.default_rng(41).integers(1,3133453,N)
B=np.random.default_rng(42).integers(2**40,2**41,N).astype(np.uint64)  # 固定位模式不变，只是换样本
def st(stop):
    L.write_kmx('/tmp/fdb.kmx', h, ops[:stop])
    cc=km.Circuit.from_file('/tmp/fdb.kmx', format='kmx')
    b=to_bits(np.array(XS,dtype=np.uint64))
    sim=km.Simulator(batch_size=N, debug_print=False, counting_operations=True, seed=999)
    sim.clear_for_shot()
    for q in range(b.shape[0]): sim.write_across_shots(km.q(q), b[q])
    sim.do(cc)
    return np.stack([sim.read_across_shots(km.q(q)).astype(np.uint8) for q in range(NQ)])
def to_int(m): return int(''.join('1' if x else '0' for x in m[::-1]), 2)
PAIRS=list(itertools.combinations(range(NQ),2))
def solve(tgt, W):
    names=[('1',)]+[(q,) for q in range(NQ)]+PAIRS
    basis=[]
    one=to_int(np.ones(N,dtype=bool))
    for nm in names:
        if nm==('1',): basis.append(one)
        elif len(nm)==1: basis.append(to_int(W[nm[0]].astype(bool)))
        else: basis.append(to_int(W[nm[0]].astype(bool)&W[nm[1]].astype(bool)))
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
    if o[0]=='HMR' and o[2] in bits and o[2] not in hpos:
        hpos[o[2]]=i; hq[o[2]]=o[1][0]
vit={}
for b,i in hpos.items():
    W=st(i); vit[b]=to_int(W[hq[b]].astype(bool))
print('目标值就绪', {b:round(float(st(hpos[b])[hq[b]].mean()),3) for b in bits})
t0=time.time(); hits=[]
for t in range(20000, len(ops), 300):
    W=st(t)
    for b,vi in vit.items():
        if t<=hpos[b]: continue
        s=solve(vi,W)
        if s is not None:
            hits.append((t,b,len(s),s[:4]))
            print(f'  命中 t={t} b{b} 项数 {len(s)} {s[:4]}', flush=True)
print(f'\n扫描完成（{time.time()-t0:.0f}s），命中 {len(hits)} 处')
