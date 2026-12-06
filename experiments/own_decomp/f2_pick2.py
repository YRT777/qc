import sys, itertools
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/p2.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/p2.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
NQ=36
XS=np.random.default_rng(31).integers(1,3133453,1200)
def state_at(stop):
    L.write_kmx('/tmp/p2b.kmx', h, ops[:stop])
    cc=km.Circuit.from_file('/tmp/p2b.kmx', format='kmx')
    n=len(XS); b=to_bits(np.array(XS,dtype=np.uint64))
    sim=km.Simulator(batch_size=n, debug_print=False, counting_operations=True, seed=888)
    sim.clear_for_shot()
    for q in range(b.shape[0]): sim.write_across_shots(km.q(q), b[q])
    sim.do(cc)
    return np.stack([sim.read_across_shots(km.q(q)).astype(np.uint8) for q in range(NQ)])
def to_int(m): return int(''.join('1' if x else '0' for x in m[::-1]), 2)
def solve(tgt, W):
    names=[('1',)]+[(q,) for q in range(NQ)]+[(a,b) for a,b in itertools.combinations(range(NQ),2)]
    basis=[]
    for nm in names:
        if len(nm)==1 and nm[0]=='1': m=np.ones(len(XS),dtype=bool)
        elif len(nm)==1: m=W[nm[0]].astype(bool)
        else: m=(W[nm[0]].astype(bool))&(W[nm[1]].astype(bool))
        basis.append(to_int(m))
    piv={}
    for k,vec in enumerate(basis):
        x=vec; cb=1<<k
        while x:
            top=x.bit_length()-1
            if top in piv: px,pc=piv[top]; x^=px; cb^=pc
            else: piv[top]=(x,cb); break
    x=tgt; cb=0
    while x:
        top=x.bit_length()-1
        if top in piv: px,pc=piv[top]; x^=px; cb^=pc
        else: return None
    return [names[k] for k in range(len(names)) if (cb>>k)&1]
hmr=[i for i,o in enumerate(ops) if o[0]=='HMR' and o[2]==1408]
print('b1408 的 HMR 位置', hmr[:3])
W0=state_at(hmr[0])
vi=to_int(W0[24].astype(bool))
print('q24 为 1 比例', W0[24].mean())
for t in (24000, 24050, 23900, 24100, 23500):
    W=state_at(t); s=solve(vi,W)
    print(f't={t}: {("项数 "+str(len(s))+" "+str(s)) if s else "无解"}')
