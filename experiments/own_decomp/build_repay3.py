"""在被删块的电路上求基，再做偿还。"""
import sys, itertools
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
NQ=36; N=600
XS=np.concatenate([np.arange(1,301), np.random.default_rng(41).integers(1,3133453,N-300)])
N=len(XS)
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/z.kmx', format='kmx')
h,ALL=L.parse_kmx('/tmp/z.kmx'); ALL=[o for o in ALL if o[0]!='INFO_TAG']
def st(ops,stop):
    L.write_kmx('/tmp/zb.kmx', h, ops[:stop])
    cc=km.Circuit.from_file('/tmp/zb.kmx', format='kmx')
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
def red(x,piv):
    cb=0
    while x:
        t=x.bit_length()-1
        if t in piv: px,pc=piv[t]; x^=px; cb^=pc
        else: return None
    return cb
bit=int(sys.argv[1]); out=sys.argv[2]
hpos=[i for i,o in enumerate(ALL) if o[0]=='HMR' and o[2]==bit][0]
hq=[o[1][0] for o in ALL if o[0]=='HMR' and o[2]==bit][0]
vi=to_int(st(ALL,hpos)[hq].astype(bool))          # v 来自原电路（块在 HMR 之后，v 不受影响）
KEEP=[o for o in ALL if o[3]!=bit]
print(f'b{bit}: HMR@{hpos} q{hq} v均值 {st(ALL,hpos)[hq].mean():.3f}；删后 {len(ALL)-len(KEEP)} 条')
found=None
for T in range(hpos+200, len(ALL), 200):
    pos=sum(1 for o in ALL[:T] if o[3]!=bit)      # 改后电路里的位置
    W=st(KEEP,pos); B2=vecs(W,D2); P=pivots(B2); V3=vecs(W,D3)
    for k,tau in enumerate(V3):
        cb=red(vi^tau,P)
        if cb is not None:
            found=(T,pos,D3[k],[D2[i] for i in range(len(D2)) if (cb>>i)&1]); break
    if found: break
if not found: raise SystemExit('无解')
T,pos,tau,free=found
print(f'命中 T={T} pos={pos}：1 个 CCZ {tau} + {len(free)} 个免费项')
ins=[('CCZ',tau,None,bit,None)]+[(('NEG',()) if nm==('1',) else (('Z',nm) if len(nm)==1 else ('CZ',nm)))+ (None,bit,None) for nm in free]
new=KEEP[:pos]+ins+KEEP[pos:]
L.write_kmx('/tmp/z2.kmx', h, new)
cc=km.Circuit.from_file('/tmp/z2.kmx', format='kmx'); cc.to_file(out, format='kmb')
d=dict(cc.operation_statistics())
print(f'写出 {out}: CCX={d.get("CCX")} CZ={d.get("CZ")} CCZ={d.get("CCZ")}')
