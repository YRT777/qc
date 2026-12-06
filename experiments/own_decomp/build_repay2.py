"""删块 + 在指定时刻插入 [一个 CCZ + 若干免费项]，全部条件于该位。"""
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
XS=np.random.default_rng(41).integers(1,3133453,N)
def load():
    c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/q.kmx', format='kmx')
    h,ops=L.parse_kmx('/tmp/q.kmx'); return h,[o for o in ops if o[0]!='INFO_TAG']
def st(ops,h,stop):
    L.write_kmx('/tmp/qb.kmx', h, ops[:stop])
    cc=km.Circuit.from_file('/tmp/qb.kmx', format='kmx')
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
def reduce_(x,piv):
    cb=0
    while x:
        t=x.bit_length()-1
        if t in piv: px,pc=piv[t]; x^=px; cb^=pc
        else: return None
    return cb

def plan(bit, T):
    h,ops=load()
    hpos=[i for i,o in enumerate(ops) if o[0]=='HMR' and o[2]==bit][0]
    hq=[o[1][0] for o in ops if o[0]=='HMR' and o[2]==bit][0]
    vi=to_int(st(ops,h,hpos)[hq].astype(bool))
    W=st(ops,h,T); B2=vecs(W,D2); P=pivots(B2); V3=vecs(W,D3)
    for k,tau in enumerate(V3):
        cb=reduce_(vi^tau,P)
        if cb is not None:
            terms=[('CCZ',D3[k])]+[(('NEG',()) if nm==('1',) else (('Z',nm) if len(nm)==1 else ('CZ',nm))) for nm in [D2[i] for i in range(len(D2)) if (cb>>i)&1]]
            return h,ops,T,bit,terms
    return None

def build(bit, T, out):
    r=plan(bit,T)
    if not r: raise SystemExit('无解')
    h,ops,T,bit,terms=r
    keep=[o for o in ops if o[3]!=bit]
    pos=sum(1 for o in ops[:T] if o[3]!=bit)
    ins=[(t[0], t[1], None, bit, None) for t in terms]
    new=keep[:pos]+ins+keep[pos:]
    L.write_kmx('/tmp/q2.kmx', h, new)
    cc=km.Circuit.from_file('/tmp/q2.kmx', format='kmx'); cc.to_file(out, format='kmb')
    d=dict(cc.operation_statistics())
    print(f'b{bit}: 删块+插 {len(terms)} 项（1 CCZ）→ CCX={d.get("CCX")} CZ={d.get("CZ")} CCZ={d.get("CCZ")} 输出 {out}')

if __name__=='__main__':
    build(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
