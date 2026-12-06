"""模拟到指定 op 位置，返回所有线的真值向量。用法: wires.py STOP [n]"""
import sys
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits

SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
def load():
    c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/w.kmx', format='kmx')
    h,ops=L.parse_kmx('/tmp/w.kmx'); return h,[o for o in ops if o[0]!='INFO_TAG']

def state_at(stop, xs, seed=12345):
    h,ops=load()
    keep=ops[:stop]
    L.write_kmx('/tmp/w2.kmx', h, keep)
    cc=km.Circuit.from_file('/tmp/w2.kmx', format='kmx')
    n=len(xs); b=to_bits(np.array(xs,dtype=np.uint64))
    sim=km.Simulator(batch_size=n, debug_print=False, counting_operations=True, seed=seed)
    sim.clear_for_shot()
    for i in range(b.shape[0]): sim.write_across_shots(km.q(i), b[i])
    sim.do(cc)
    W={}
    for q in range(36):
        try: W[q]=sim.read_across_shots(km.q(q)).astype(np.uint8)
        except Exception: W[q]=np.zeros(n,dtype=np.uint8)
    return W

if __name__=='__main__':
    stop=int(sys.argv[1]); n=int(sys.argv[2]) if len(sys.argv)>2 else 5000
    xs=np.random.default_rng(2).integers(1,3133453,n)
    W=state_at(stop,xs)
    print('停在 op', stop)
    for q in range(36):
        v=W[q]; print(f'  q{q:2d} 为 1 的比例 {v.mean():.3f}')
