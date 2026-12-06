"""v8 vs 经典 BM 的对比。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from bm4_v8 import build_v7, gm, ginv
from bm_verify2 import bm_classic

def run(c, s0,s1,s2,s3):
    sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
    sim.use_same_registers_as(c)
    vals=np.zeros((16,1),dtype=bool)
    for k,v in enumerate((s0,s1,s2,s3)):
        for j in range(4): vals[4*k+j,0]=bool((v>>j)&1)
    sim.write_across_shots(km.array([km.q(i) for i in range(16)]), vals)
    sim.do(c)
    return [sum(int(np.asarray(sim.read_across_shots(km.q(16+4*k+j)))[0])<<j for j in range(4)) for k in range(4)]

if __name__ == '__main__':
    L=build_v7()
    c=km.Circuit('\n'.join(L))
    ok=0; tot=0; fails=[]
    for s0 in range(0,8,2):
        for s1 in range(0,8,2):
            for s2 in (0,2):
                tot+=1
                got=run(c,s0,s1,s2,0)
                exp,_=bm_classic([s0,s1,s2,0], n=4)
                e=exp+[0]*(4-len(exp))
                if got==e: ok+=1
                elif len(fails)<4: fails.append((s0,s1,s2,got,e))
    print(f'v8 vs 经典: {ok}/{tot}')
    for f in fails: print(f'  s=[{f[0]},{f[1]},{f[2]},0]: 电路={f[3]} 经典={f[4]}')
