"""电路 vs 经典 BM 的正确性对比（4 轮，GF(2^4)）。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from bm4_v7 import build_v7, gm, ginv
from bm_verify2 import bm_classic

def run_circuit(c, s0,s1,s2,s3, B=1):
    sim=km.Simulator(batch_size=B, debug_print=False, seed=1)
    sim.use_same_registers_as(c)
    vals=np.zeros((16,B),dtype=bool)
    for k,v in enumerate((s0,s1,s2,s3)):
        for j in range(4):
            vals[4*k+j, :] = bool((v>>j)&1)
    sim.write_across_shots(km.array([km.q(i) for i in range(16)]), vals)
    sim.do(c)
    C=[]
    for k in range(4):
        got=0
        for j in range(4):
            got |= (int(np.asarray(sim.read_across_shots(km.q(16+4*k+j)))[0])<<j)
        C.append(got)
    return C

if __name__ == '__main__':
    L=build_v7()
    c=km.Circuit('\n'.join(L))
    print('电路构建完成，开始对比...')
    ok=0; tot=0; fails=[]
    for s0 in range(0,8,2):
        for s1 in range(0,8,2):
            tot+=1
            got=run_circuit(c, s0,s1,0,0)
            exp,Lc=bm_classic([s0,s1,0,0], n=4)
            n=max(len(exp),4)
            e=exp+[0]*(n-len(exp))
            if got==e[:4]: ok+=1
            else:
                if len(fails)<3: fails.append((s0,s1,got,e[:4]))
    print(f'对比: {ok}/{tot}')
    if fails:
        print('失败样例:')
        for f in fails: print(f'  s0={f[0]} s1={f[1]}: 电路={f[2]} 经典={f[3]}')
