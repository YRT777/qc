"""逐轮验证：每轮单独构建电路，读 C/L/m 的中间值。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from bm4_v7 import build_v7, gm, ginv

def read_C(sim):
    out=[]
    for k in range(4):
        v=0
        for j in range(4):
            v |= (int(np.asarray(sim.read_across_shots(km.q(16+4*k+j)))[0])<<j)
        out.append(v)
    return out

def read_LM(sim):
    L=sum(int(np.asarray(sim.read_across_shots(km.q(64+j)))[0])<<j for j in range(3))
    M=sum(int(np.asarray(sim.read_across_shots(km.q(67+j)))[0])<<j for j in range(3))
    return L,M

if __name__ == '__main__':
    L=build_v7()
    c=km.Circuit('\n'.join(L))
    for s0,s1 in ((2,2),(2,4),(4,4),(6,6)):
        sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
        sim.use_same_registers_as(c)
        vals=np.zeros((16,1),dtype=bool)
        for k,v in enumerate((s0,s1,0,0)):
            for j in range(4):
                vals[4*k+j,0] = bool((v>>j)&1)
        sim.write_across_shots(km.array([km.q(i) for i in range(16)]), vals)
        sim.do(c)
        C=read_C(sim); Lv,Mv=read_LM(sim)
        print(f's=[{s0},{s1},0,0]: C={C} L={Lv} m={Mv}')
