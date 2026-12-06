"""2L <= i 的精确条件：L ∈ {0..i//2} 的 OR。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from bm4_exact import and_chain, eq_const, BA

def or_chain(bits,out,t,ba):
    L=[]; n=len(bits)
    if n==0: return L
    if n==1:
        L.append(f'CX {bits[0]} {out}'); return L
    L.append(f'CX {bits[0]} {out}')
    for j in range(1,n):
        L.append(f'CCX {out} {bits[j]} {t}')
        L.append(f'CX {bits[j]} {out}')
        L.append(f'CX {t} {out}')
        L.append(f'HMR {t} {ba.next()}')
    return L

def two_l_le_i(Lbits, i, out, t, eq_out, ba):
    """out = (2L <= i)"""
    vals = [v for v in range(8) if 2*v <= i]
    L=[]
    eqs=[]
    for k,v in enumerate(vals):
        tmp=f'q{200+k}'
        L += eq_const(Lbits, v, tmp, t, ba)
        eqs.append(tmp)
    if len(eqs)==1:
        L.append(f'CX {eqs[0]} {out}')
    else:
        L += or_chain(eqs, out, t, ba)
    # 清 eqs
    for e in eqs:
        L.append(f'HMR {e} {ba.next()}')
    return L

if __name__ == '__main__':
    Lb=['q0','q1','q2']
    out='q10'; t='q11'
    for i in (0,1,2,3):
        ba=BA(0)
        L = two_l_le_i(Lb, i, out, t, None, ba)
        c=km.Circuit('\n'.join(L))
        st=c.operation_statistics()
        print(f'i={i}: {len(L)} 行, T={st.num_toffoli_like}, L 集合={[v for v in range(8) if 2*v<=i]}')
        ok=0; tot=8
        for v in range(8):
            sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
            sim.use_same_registers_as(c)
            bits=[(v>>j)&1 for j in range(3)]+[0]*250
            sim.write_across_shots(km.array([km.q(j) for j in range(253)]),
                                   np.array([[bool(b) for b in bits]]).T)
            sim.do(c)
            got=int(np.asarray(sim.read_across_shots(km.q(10)))[0])
            exp=1 if 2*v<=i else 0
            if got==exp: ok+=1
        print(f'  真值: {ok}/{tot} ' + ('OK' if ok==tot else 'FAIL'))
