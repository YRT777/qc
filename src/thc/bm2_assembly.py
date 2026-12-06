"""2 轮 BM 最小组装（验证接口）。

i=0: d = S[0]（无 C 项）
i=1: d = S[1] ^ C[1]·S[0]

寄存器：
  S: q0..q15（4 个 syndrome）
  C: q16..q31（C[0]=1 固定）
  B: q32..q47（B[0]=1 固定）
  b: q48..q51
  D: q52..q55
  DN: q56（d≠0）
  coef: q57..q60
  T: q61..q68
  TC: q69..q70（CCCX 临时）
  DN_A: q71（AND 临时）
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

from or_tree import or_tree

def mul4(a,b,c,t,b0=100):
    L=[]
    for i in range(4):
        for j in range(4):
            L.append(f'CCX {b[i]} {a[j]} {t[i+j]}')
    for k in reversed(range(4)):
        L.append(f'CX {t[4+k]} {t[k]}')
        if k+1<4: L.append(f'CX {t[4+k]} {t[k+1]}')
    for i in range(4):
        L.append(f'CX {t[i]} {c[i]}')
    for i in range(8):
        L.append(f'HMR {t[i]} b{b0+i}')
    return L

if __name__ == '__main__':
    S=[[f'q{4*k+i}' for i in range(4)] for k in range(4)]
    C=[[f'q{16+4*k+i}' for i in range(4)] for k in range(4)]
    B=[[f'q{32+4*k+i}' for i in range(4)] for k in range(4)]
    bR=[f'q{48+i}' for i in range(4)]
    D=[f'q{52+i}' for i in range(4)]
    DN='q56'
    coef=[f'q{57+i}' for i in range(4)]
    T=[f'q{61+i}' for i in range(8)]
    TC='q69'; TC2='q70'; DNA='q71'

    L=[]
    L.append('X q16'); L.append('X q32'); L.append('X q48')   # C[0]=B[0]=b0=1

    # === 轮 0 ===
    for j in range(4): L.append(f'CX {S[0][j]} {D[j]}')
    # d_nz
    sub,_ = or_tree(D, DN, DNA, 20)
    L += sub
    # (简化：先不更新 C)

    # === 轮 1 ===
    for j in range(4): L.append(f'CX {S[1][j]} {D[j]}')
    L += mul4(C[1], S[0], D, T)   # D ^= C[1]*S[0]

    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'2 轮 BM（简化）: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}')
    print()
    print('⚠️ 这个版本只验证「d 的计算 + d_nz」，不含 C/B 更新')
    print('   ⇒ 因为 C/B 更新需要「条件」，而条件门要 CCCX')
    print()
    print('⇒ 接口验证：d 是否正确？')
    # 验证 i=1 的 d
    ok=0; tot=0
    for s0 in range(16):
        for s1 in range(16):
            tot+=1
            sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
            sim.use_same_registers_as(c)
            bits=[0]*72
            for j in range(4):
                bits[j]=(s0>>j)&1
                bits[4+j]=(s1>>j)&1
            sim.write_across_shots(km.array([km.q(i) for i in range(72)]),
                                   np.array([[bool(v) for v in bits]]).T)
            sim.do(c)
            # ⚠️ 注意：D 是「两轮叠加的」，最终 = S[0] XOR S[1] XOR C[1]*S[0]
            got=sum(int(np.asarray(sim.read_across_shots(km.q(52+j)))[0])<<j for j in range(4))
            exp = s0 ^ s1 ^ gm(1, s0)   # C[1]=0（未初始化）
            if got==exp: ok+=1
            if tot>=100: break
        if tot>=100: break
    print(f'd 的真值（前 100 组合）: {ok}/{tot}' + (' OK' if ok==tot else ' FAIL'))
