"""删块 + 在其后某时刻插入一系列条件 CZ/Z/NEG 偿还。用法 build_repay.py BIT T [out]"""
import sys, itertools
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
NQ=36; N=800
XS=np.random.default_rng(41).integers(1,3133453,N)
def load():
    c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/br.kmx', format='kmx')
    h,ops=L.parse_kmx('/tmp/br.kmx'); return h,[o for o in ops if o[0]!='INFO_TAG']
def st(ops,h,stop):
    L.write_kmx('/tmp/brb.kmx', h, ops[:stop])
    cc=km.Circuit.from_file('/tmp/brb.kmx', format='kmx')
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
def solve_all(tgt,basis):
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

bit=int(sys.argv[1]); T=int(sys.argv[2]); out=sys.argv[3] if len(sys.argv)>3 else '/tmp/rep.kmb'
h,ops=load()
hpos=[i for i,o in enumerate(ops) if o[0]=='HMR' and o[2]==bit][0]
hq=[o[1][0] for o in ops if o[0]=='HMR' and o[2]==bit][0]
vi=to_int(st(ops,h,hpos)[hq].astype(bool))
W=st(ops,h,T); B=basis_of(W)
terms=solve_all(vi,B)
print(f'b{bit} 在 t={T} 的解：{len(terms) if terms else None} 项')
if not terms: raise SystemExit('无解')
# 删块
keep=[o for o in ops if o[3]!=bit]
# 找 t 在 keep 中的对应位置
shift=sum(1 for o in ops[:T] if o[3]==bit)
ins=shift+ (T-shift)  # 原 T 之后删除的条目已去掉
pos=sum(1 for o in ops[:T] if o[3]!=bit)
new=keep[:pos]
for nm in terms:
    if nm==('1',): new.append(('NEG',(),None,None,None))
    elif len(nm)==1: new.append(('Z',(nm[0],),None,None,None))
    elif len(nm)==2: new.append(('CZ',(nm[0],nm[1]),None,None,None))
    else: new.append(('CCZ',(nm[0],nm[1],nm[2]),None,None,None))
# 全部加上条件 bit
new2=[]
for o in new:
    nm2,w2,b2,c2,a2=o
    if o in new[-(len(terms)):]: pass
new=new[:pos]+[tuple(list(x) if False else (x[0],x[1],x[2],bit,x[4])) for x in new[pos:]]+keep[pos:]
L.write_kmx('/tmp/br2.kmx', h, new)
cc=km.Circuit.from_file('/tmp/br2.kmx', format='kmx'); cc.to_file(out, format='kmb')
d=dict(cc.operation_statistics())
print('写出', out, 'CCX', d.get('CCX'), 'CZ', d.get('CZ'), 'CCZ', d.get('CCZ'))
