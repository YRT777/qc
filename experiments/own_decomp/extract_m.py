"""抽出每个旋转的系数向量 m_k(x)：该旋转所在线在那一刻的值。"""
import sys, json
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
import invsqrt_lib as L
from fast_eval import to_bits
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/em.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/em.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
zp=[(i,o) for i,o in enumerate(ops) if o[0]=='Z_POW']
print('旋转数', len(zp))
XS=np.random.default_rng(4).integers(1,3133453,3000)
XS=np.concatenate([np.arange(1,201), XS])
M=np.zeros((len(zp), len(XS)), dtype=np.uint8)
for k,(i,o) in enumerate(zp):
    keep=ops[:i]
    L.write_kmx('/tmp/em2.kmx', h, keep)
    cc=km.Circuit.from_file('/tmp/em2.kmx', format='kmx')
    n=len(XS); b=to_bits(np.array(XS,dtype=np.uint64))
    sim=km.Simulator(batch_size=n, debug_print=False, counting_operations=True, seed=777)
    sim.clear_for_shot()
    for q in range(b.shape[0]): sim.write_across_shots(km.q(q), b[q])
    sim.do(cc)
    tgt=o[1][0]
    M[k]=sim.read_across_shots(km.q(tgt)).astype(np.uint8)
    if k%10==0: print(f'  k={k} op={i} q={tgt} 均值 {M[k].mean():.3f}', flush=True)
np.savez_compressed('/tmp/mat.npz', M=M, XS=XS, ang=np.array([float(o[4]) for _,o in zp]),
                    ops=np.array([i for i,_ in zp]), q=np.array([o[1][0] for _,o in zp]))
print('已存 /tmp/mat.npz，矩阵', M.shape)
