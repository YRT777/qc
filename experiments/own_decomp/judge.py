"""全量判电路：相位 vs 定点目标，容差按 r>>25。用法 judge.py CIRCUIT [salt]"""
import sys, hashlib, math
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
from fast_eval import to_bits
MASK=(1<<64)-1

def judge(path, salt='', chunk=400000, n_all=3133452, verbose=True):
    c=km.Circuit.from_file(path, format='kmb')
    h=hashlib.sha256(open(path,'rb').read()).hexdigest()
    seed=int(hashlib.sha256(f'{h}{salt}'.encode()).hexdigest(),16) if salt else int(h,16)
    bad=[]
    for s in range(1,n_all+1,chunk):
        e=min(s+chunk,n_all+1); xs=np.arange(s,e,dtype=np.uint64); n=len(xs)
        sim=km.Simulator(batch_size=n, debug_print=False, counting_operations=True, seed=seed)
        sim.clear_for_shot()
        b=to_bits(xs)
        for i in range(b.shape[0]): sim.write_across_shots(km.q(i), b[i])
        sim.do(c)
        # 相位：read_shot_phase 是半圈，乘 2^63 换成 2^-64 圈
        ph=np.array([int(round(float(sim.read_shot_phase(i))*2**63)) for i in range(n)], dtype=np.uint64)
        rs=[math.isqrt((1<<130)//int(x)) for x in xs]
        tg=np.array([((r+1)>>1)&MASK for r in rs], dtype=np.uint64)
        tl=np.array([min(r>>25,1<<63) for r in rs], dtype=np.uint64)
        err=(ph-tg).view(np.int64)
        used=np.abs(err).view(np.uint64)
        idx=np.flatnonzero(used>tl)
        if len(idx): bad.extend((xs[idx]+0).tolist())
    if verbose:
        print(f'{path.split("/")[-1]}: 失败 {len(bad)} / {n_all}')
        if bad: print('  前 8 个:', bad[:8])
    return bad

if __name__=='__main__':
    judge(sys.argv[1], sys.argv[2] if len(sys.argv)>2 else '')
