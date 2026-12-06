"""4 轮 BM 的精确条件（修正两处近似）。

修正 1：m==1 = m[0] AND NOT m[1] AND NOT m[2]
        m==2 = NOT m[0] AND m[1] AND NOT m[2]
修正 2：replace = d_nz AND (2L<=i)，其中 2L<=i 用 L 的量子比较
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

class BA:
    def __init__(self,s=0): self.n=s
    def next(self):
        v=self.n; self.n+=1; return f'b{v}'

def and_chain(bits,out,t,ba):
    L=[]; n=len(bits)
    if n==0: return L
    if n==1:
        L.append(f'CX {bits[0]} {out}'); return L
    L.append(f'CCX {bits[0]} {bits[1]} {out}')
    for j in range(2,n):
        L.append(f'CCX {out} {bits[j]} {t}')
        L.append(f'HMR {out} {ba.next()}')
        L.append(f'CX {t} {out}')
        L.append(f'HMR {t} {ba.next()}')
    return L

def eq_const(bits, val, out, t, ba):
    """out = (bits == val)，用 X 取反 + AND"""
    L=[]; invs=[]
    for j in range(len(bits)):
        if not ((val>>j)&1):
            L.append(f'X {bits[j]}'); invs.append(bits[j])
    L += and_chain(bits, out, t, ba)
    for b in invs: L.append(f'X {b}')
    return L

if __name__ == '__main__':
    # 验证 eq_const（3 位 == 1）
    Mb=['q0','q1','q2']
    out='q10'; t='q11'
    ba=BA(0)
    L = eq_const(Mb, 1, out, t, ba)
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'm==1: {len(L)} 行, T={st.num_toffoli_like}')
    ok=0; tot=8
    for v in range(8):
        sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
        sim.use_same_registers_as(c)
        bits=[(v>>i)&1 for i in range(3)]+[0]*9
        sim.write_across_shots(km.array([km.q(i) for i in range(12)]),
                               np.array([[bool(b) for b in bits]]).T)
        sim.do(c)
        got=int(np.asarray(sim.read_across_shots(km.q(10)))[0])
        exp=1 if v==1 else 0
        if got==exp: ok+=1
    print(f'真值: {ok}/{tot} ' + ('OK' if ok==tot else 'FAIL'))
