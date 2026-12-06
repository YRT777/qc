"""1 轮 BM（i=0），正确的寄存器规划：C[0] 是 4 位（q4..q7）。

期望：C[0] = 1 XOR (s0≠0 ? s0 : 0)   （4 位）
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
def ginv(a):
    if a==0: return 0
    r=1
    for _ in range(14): r=gm(r,a)
    return r

class BA:
    def __init__(self, s=0): self.n=s
    def next(self):
        v=self.n; self.n+=1; return f'b{v}'

if __name__ == '__main__':
    S0=[f'q{i}' for i in range(4)]        # q0..q3
    C0=[f'q{4+i}' for i in range(4)]      # q4..q7（4 位！）
    B0=[f'q{8+i}' for i in range(4)]      # q8..q11（B[0]=1 → 只有 bit0 是 1）
    DN='q12'
    gB=[f'q{16+i}' for i in range(4)]
    T=['q{20+i}' for i in range(8)]
    ba=BA(0)
    L=[]
    # C[0] 初值 = 1（4 位定点，即 [1,0,0,0]）
    L.append('X q4')
    # B[0] 初值 = 1
    L.append('X q8')
    # d_nz = OR(S0)
    L.append(f'CX {S0[0]} {DN}')
    for j in range(1,4):
        L.append(f'CCX {DN} {S0[j]} q30')
        L.append(f'CX {S0[j]} {DN}')
        L.append(f'CX q30 {DN}')
        L.append(f'HMR q30 {ba.next()}')
    # gated_s0 = d_nz ? S0 : 0
    for i in range(4):
        L.append(f'CCX {DN} {S0[i]} {gB[i]}')
    # C[0] ^= gated_s0（因为 B[0]=1，乘法就是直接加）
    for i in range(4):
        L.append(f'CX {gB[i]} {C0[i]}')
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'1 轮 BM（i=0，正确规划）: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}')
    ok=0; tot=16
    for s0 in range(16):
        sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
        sim.use_same_registers_as(c)
        bits=[(s0>>i)&1 for i in range(4)]+[0]*26
        sim.write_across_shots(km.array([km.q(i) for i in range(30)]),
                               np.array([[bool(v) for v in bits]]).T)
        sim.do(c)
        gotC=sum(int(np.asarray(sim.read_across_shots(km.q(4+i)))[0])<<i for i in range(4))
        expC = (1 ^ s0) if s0 else 1
        if gotC==expC: ok+=1
        else: print(f'  s0={s0}: C={gotC} exp={expC} ✗')
    print(f'真值: {ok}/{tot} ' + ('OK' if ok==tot else 'FAIL'))
