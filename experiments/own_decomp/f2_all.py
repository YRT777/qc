"""对全部候选块的相位函数做 F2 二次型搜索（多时刻共用一次抽取）。"""
import sys, itertools
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/f2.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/f2.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
NQ=36
XS=np.random.default_rng(31).integers(1,3133453,1200)
def state_at(stop):
    keep=ops[:stop]; L.write_kmx('/tmp/f2b.kmx', h, keep)
    cc=km.Circuit.from_file('/tmp/f2b.kmx', format='kmx')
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

bits=[1408,606,650,694,738,782,826,870,914,958]
# 每块的测量时刻 = 该位第一次出现（HMR）
hmr_at={}
for i,o in enumerate(ops):
    if o[0]=='HMR' and o[2] is not None and o[2] in bits and o[2] not in hmr_at:
        hmr_at[o[2]]=i
print('测量时刻:', hmr_at)
vit={}
for b,i in hmr_at.items():
    W=state_at(i)                # HMR 之前（此时线还持有值）
    # v = 被测量那根线的值，即 HMR 的 target
    tgt_q=[o[1][0] for o in ops if o[0]=='HMR' and o[2]==b][0]
    vit[b]=(tgt_q, to_int(W[tgt_q].astype(bool)))
    print(f'  b{b}: q{tgt_q} 为 1 比例 {W[tgt_q].mean():.3f}')
ts=[21000,22000,24000,26000,28000,32000,34000,35000]
for t in ts:
    W=state_at(t)
    hit=[]
    for b,(q,vi) in vit.items():
        if t <= hmr_at[b]: continue          # 只考虑测量之后
        s=solve(vi,W)
        if s is not None: hit.append((b,len(s)))
    print(f't={t}: 命中 {hit if hit else "无"}', flush=True)
