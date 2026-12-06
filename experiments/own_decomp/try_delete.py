"""删掉指定 kmx op 区间，比较最终相位。用法: try_delete.py LO HI [n]"""
import sys
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
import kickmix as km
import invsqrt_lib as L

SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
BASE='/tmp/inv_base.kmx'

def prep():
    c=km.Circuit.from_file(SRC, format='kmb'); c.to_file(BASE, format='kmx')
    header, ops = L.parse_kmx(BASE)
    ops=[o for o in ops if o[0]!='INFO_TAG']
    return header, ops

def write(header, ops, path):
    L.write_kmx(path, header, ops)

def phases(circ, xs, seed=11):
    sim=km.Simulator(batch_size=len(xs), debug_print=False, counting_operations=True, seed=seed)
    sim.clear_for_shot()
    arr=np.array(xs,dtype=np.uint64)
    for i in range(22):
        sim.write_across_shots(km.q(i), ((arr >> np.uint64(i)) & np.uint64(1)).astype(bool))
    sim.do(circ)
    return np.array([float(sim.read_shot_phase(i)) for i in range(len(xs))])

def main():
    lo,hi=int(sys.argv[1]),int(sys.argv[2])
    n=int(sys.argv[3]) if len(sys.argv)>3 else 32
    header, ops = prep()
    print('op 总数', len(ops))
    print('区间首条:', str(ops[lo])[:70])
    print('区间末条:', str(ops[hi])[:70])
    kept=ops[:lo]+ops[hi+1:]
    write(header, ops, '/tmp/c_base.kmx'); write(header, kept, '/tmp/c_cut.kmx')
    a=km.Circuit.from_file('/tmp/c_base.kmx', format='kmx')
    b=km.Circuit.from_file('/tmp/c_cut.kmx', format='kmx')
    rng=np.random.default_rng(5); xs=rng.integers(1,3133453,n).tolist()
    p0=phases(a,xs); p1=phases(b,xs)
    d=np.abs(((p0-p1)+0.5)%1.0-0.5)
    print(f'相位不同: {int((d>1e-9).sum())}/{n}；最大差 {d.max():.4f} turns')
    for i in np.argsort(-d)[:4]:
        print(f'   x={xs[i]:8d} 原{p0[i]:+.4f} 删{p1[i]:+.4f} 差{p0[i]-p1[i]:+.4f}')
main()
