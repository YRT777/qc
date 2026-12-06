"""删窗口后：查相位(mod1) + x 复原 + 临时位清零。"""
import sys
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
import kickmix as km
import invsqrt_lib as L
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'

def build(lo,hi,drop=True):
    c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/b.kmx', format='kmx')
    h,ops=L.parse_kmx('/tmp/b.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
    if drop: ops=ops[:lo]+ops[hi+1:]
    L.write_kmx('/tmp/o.kmx', h, ops)
    return km.Circuit.from_file('/tmp/o.kmx', format='kmx')

def probe(circ, xs, seed=11):
    n=len(xs); sim=km.Simulator(batch_size=n, debug_print=False, counting_operations=True, seed=seed)
    sim.clear_for_shot()
    arr=np.array(xs,dtype=np.uint64)
    for i in range(22):
        sim.write_across_shots(km.q(i), ((arr>>np.uint64(i))&np.uint64(1)).astype(bool))
    sim.do(circ)
    back=np.zeros(n,dtype=np.int64)
    for i in range(22):
        back |= sim.read_across_shots(km.q(i)).astype(np.int64)<<i
    st=dict(circ.operation_statistics())
    return back, st

lo,hi=int(sys.argv[1]),int(sys.argv[2]); n=int(sys.argv[3]) if len(sys.argv)>3 else 24
rng=np.random.default_rng(7); xs=rng.integers(1,3133453,n).tolist()
a=build(lo,hi,drop=False); b=build(lo,hi,drop=True)
ba,sa=probe(a,xs); bb,sb=probe(b,xs)
print(f'原: CCX={sa.get("CCX",0)}  删后: CCX={sb.get("CCX",0)}  ⇒ 省 {sa.get("CCX",0)-sb.get("CCX",0)}')
print(f'x 复原: 原 {int((ba==np.array(xs)).sum())}/{n}  删后 {int((bb==np.array(xs)).sum())}/{n}')
