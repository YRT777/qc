"""秒级评估器：给定电路，批量算相位+x复原，不做 kickmix 反复解析。"""
import sys, time
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km

def to_bits(vals, w=22):
    v=np.asarray(vals,dtype=np.uint64)
    return ((v[None,:] >> np.arange(w,dtype=np.uint64)[:,None]) & 1) == 1

def evaluate(circ, xs, seed=11):
    n=len(xs)
    sim=km.Simulator(batch_size=n, debug_print=False, counting_operations=True, seed=seed)
    sim.clear_for_shot()
    b=to_bits(xs)
    for i in range(b.shape[0]):
        sim.write_across_shots(km.q(i), b[i])
    sim.do(circ)
    back=np.zeros(n,dtype=np.int64)
    for i in range(b.shape[0]):
        back |= sim.read_across_shots(km.q(i)).astype(np.int64)<<i
    ph=np.array([float(sim.read_shot_phase(i)) for i in range(n)])
    return back, ph

if __name__=='__main__':
    t0=time.time(); c=km.Circuit.from_file('/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb', format='kmb')
    print(f'加载 {time.time()-t0:.1f}s')
    for n in (64, 512, 4096):
        xs=np.random.default_rng(1).integers(1,3133453,n).tolist()
        t=time.time(); back,ph=evaluate(c,xs); dt=time.time()-t
        ok=int((back==np.array(xs)).sum())
        print(f'n={n:5d}  耗时 {dt:6.2f}s  x复原 {ok}/{n}')
