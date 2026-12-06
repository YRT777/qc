"""跨时刻贪心：每步在所有 (时刻, 二阶项) 里挑最能降距离的，K 步。"""
import sys, itertools, time
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/fm.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/fm.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
NQ=36; N=600; K=25
XS=np.random.default_rng(41).integers(1,3133453,N)
def st(stop):
    L.write_kmx('/tmp/fmb.kmx', h, ops[:stop])
    cc=km.Circuit.from_file('/tmp/fmb.kmx', format='kmx')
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
bits=[1408,606,650,694,738,782,826,870,914,958]
hpos={}; hq={}
for i,o in enumerate(ops):
    if o[0]=='HMR' and o[2] in bits and o[2] not in hpos: hpos[o[2]]=i; hq[o[2]]=o[1][0]
vit={b:to_int(st(hpos[b])[hq[b]].astype(bool)) for b in bits}
# 预抽所有时刻的基
ts=list(range(20000,len(ops),200))
BAG=[]
t0=time.time()
for t in ts:
    BAG.append((t,basis_of(st(t))))
print(f'基抽取完成 {len(BAG)} 个时刻（{time.time()-t0:.0f}s）')
for b,vi in vit.items():
    r=vi; picked=[]
    for step in range(K):
        if r==0: break
        best=None
        for t,B in BAG:
            if t<=hpos[b]: continue
            for k,vec in enumerate(B):
                d=bin(r^vec).count('1')
                if best is None or d<best[0]: best=(d,t,k)
        d,t,k=best
        picked.append((t,names[k])); r^=BAG[[x[0] for x in BAG].index(t)][1][k]
    print(f'b{b}: {"成功 "+str(len(picked))+" 项" if r==0 else "失败，残差 "+str(bin(r).count("1"))+"/"+str(N)}', flush=True)
    if r==0: print('   ', picked, flush=True)
