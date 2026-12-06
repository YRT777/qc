"""拆轮验证：分别构建 1/2/3/4 轮电路，看每步的 C。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
import bm4_v7

_orig = bm4_v7.build_v7

def build_n(n):
    """构建 n 轮（hack：改 module 的 range）"""
    src = bm4_v7.build_v7.__code__
    # 简单做法：复制函数但改 range(4) -> range(n)
    import re, inspect
    txt = inspect.getsource(bm4_v7.build_v7)
    txt = txt.replace('def build_v7():', 'def build_n():')
    txt = txt.replace('for i in range(4):', f'for i in range({n}):')
    ns = dict(bm4_v7.__dict__)
    exec(txt, ns)
    return ns['build_n']()

if __name__ == '__main__':
    from bm4_v7 import gm, ginv
    def bm_trace(synd):
        C=[1]; B=[1]; L=0; m=1; b=1
        states=[]
        for i in range(4):
            d=synd[i]
            for j in range(1,L+1):
                if j<len(C): d^=gm(C[j],synd[i-j])
            if d==0: m+=1
            elif 2*L<=i:
                T=C[:]; coef=gm(d,ginv(b))
                need=len(B)+m
                while len(C)<need: C.append(0)
                for j in range(len(B)): C[j+m]^=gm(coef,B[j])
                L=i+1-L; B=T; b=d; m=1
            else:
                coef=gm(d,ginv(b))
                need=len(B)+m
                while len(C)<need: C.append(0)
                for j in range(len(B)): C[j+m]^=gm(coef,B[j])
                m+=1
            states.append((C[:],L,m))
        return states

    s0,s1=2,2
    st=bm_trace([s0,s1,0,0])
    print(f'经典 s=[{s0},{s1},0,0] 的逐步状态:')
    for i,(C,L,m) in enumerate(st): print(f'  轮{i}: C={C} L={L} m={m}')
    print()
    print('电路各步:')
    for n in (1,2,3,4):
        Ln=build_n(n)
        c=km.Circuit('\n'.join(Ln))
        sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
        sim.use_same_registers_as(c)
        vals=np.zeros((16,1),dtype=bool)
        for k,v in enumerate((s0,s1,0,0)):
            for j in range(4): vals[4*k+j,0]=bool((v>>j)&1)
        sim.write_across_shots(km.array([km.q(i) for i in range(16)]), vals)
        sim.do(c)
        C=[sum(int(np.asarray(sim.read_across_shots(km.q(16+4*k+j)))[0])<<j for j in range(4)) for k in range(4)]
        Lv=sum(int(np.asarray(sim.read_across_shots(km.q(64+j)))[0])<<j for j in range(3))
        Mv=sum(int(np.asarray(sim.read_across_shots(km.q(67+j)))[0])<<j for j in range(3))
        print(f'  {n} 轮: C={C} L={Lv} m={Mv}')
