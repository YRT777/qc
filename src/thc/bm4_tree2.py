"""GF(2^4) 的乘加：用 HMR 清临时（16 T，不是 32）。

结构：
  1) T ^= C[1]·S[0]        （16 CCX）
  2) F ^= T                （CX，0 T）
  3) HMR T（清空，0 T）    ← 关键：不用 undo
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

PRIM=0b10011
def gm(a,b):
    r=0
    while b:
        if b&1: r^=a
        b>>=1; a<<=1
        if a&0x10: a^=PRIM
    return r&0xF

def mul4_into(a, b, c):
    L=[]
    for i in range(4):
        for j in range(4):
            L.append(f'CCX {b[i]} {a[j]} {c[i+j]}')
    for k in reversed(range(4)):
        L.append(f'CX {c[4+k]} {c[k]}')
        if k+1<4: L.append(f'CX {c[4+k]} {c[k+1]}')
    return L

if __name__ == '__main__':
    S0=[f'q{i}' for i in range(4)]
    C1=[f'q{20+i}' for i in range(4)]
    T=[f'q{56+i}' for i in range(8)]
    F=[f'q{72+i}' for i in range(4)]
    L=[]
    L += mul4_into(C1, S0, T)
    for i in range(4): L.append(f'CX {T[i]} {F[i]}')
    # HMR 清 T（8 位）
    for i in range(8): L.append(f'HMR {T[i]} b{i}')
    c = km.Circuit('\n'.join(L))
    st = c.operation_statistics()
    print(f'乘加（HMR 清）: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}')
    ok=0; tot=0
    for a in range(16):
        for b in range(16):
            tot+=1
            sim = km.Simulator(batch_size=1, debug_print=False, seed=1)
            sim.use_same_registers_as(c)
            bits=[0]*76
            for i in range(4):
                bits[20+i] = (a>>i)&1
                bits[i] = (b>>i)&1
            sim.write_across_shots(km.array([km.q(i) for i in range(76)]),
                                   np.array([[bool(v) for v in bits]]).T)
            sim.do(c)
            got=sum(int(np.asarray(sim.read_across_shots(km.q(72+i)))[0])<<i for i in range(4))
            t_left = sum(int(np.asarray(sim.read_across_shots(km.q(56+i)))[0])<<i for i in range(8))
            if got==gm(a,b) and t_left==0: ok+=1
    print(f'真值（F 正确且 T 清空）: {ok}/{tot} {"✓" if ok==tot else "✗"}')
