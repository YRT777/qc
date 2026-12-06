"""2L≤i 的精确条件（按轮次选）：i=0,1 → L==0；i=2,3 → L≤1。

L≤1 = NOT L[1] AND NOT L[2]
L==0 = NOT L[0] AND NOT L[1] AND NOT L[2]
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from bm4_final import BA

def le1(Lb, out, t, ba):
    """out = (L <= 1) = NOT L[1] AND NOT L[2]"""
    L=[]
    L.append(f'X {Lb[1]}'); L.append(f'X {Lb[2]}')
    # out = L[1] AND L[2]（现在是 NOT 的 AND）
    L.append(f'CCX {Lb[1]} {Lb[2]} {out}')
    L.append(f'X {Lb[1]}'); L.append(f'X {Lb[2]}')
    return L

def eq0(Lb, out, t, ba):
    """out = (L == 0)"""
    L=[]
    for b in Lb: L.append(f'X {b}')
    # AND 三位
    L.append(f'CCX {Lb[0]} {Lb[1]} {t}')
    L.append(f'CCX {t} {Lb[2]} {out}')
    L.append(f'HMR {t} {ba.next()}')
    for b in Lb: L.append(f'X {b}')
    return L

if __name__ == '__main__':
    Lb=['q0','q1','q2']
    for name, fn, out in [('L<=1', le1, 'q10'), ('L==0', eq0, 'q10')]:
        ba=BA(0)
        L = fn(Lb, out, 'q11', ba)
        c=km.Circuit('\n'.join(L))
        st=c.operation_statistics()
        print(f'{name}: {len(L)} 行, T={st.num_toffoli_like}')
        ok=0; tot=8
        for v in range(8):
            sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
            sim.use_same_registers_as(c)
            bits=[(v>>j)&1 for j in range(3)]+[0]*9
            sim.write_across_shots(km.array([km.q(j) for j in range(12)]),
                                   np.array([[bool(b) for b in bits]]).T)
            sim.do(c)
            got=int(np.asarray(sim.read_across_shots(km.q(10)))[0])
            exp = (1 if v<=1 else 0) if name=='L<=1' else (1 if v==0 else 0)
            if got==exp: ok+=1
        print(f'  真值: {ok}/{tot} ' + ('OK' if ok==tot else 'FAIL'))
