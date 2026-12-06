"""GF(2^4) 的 BM 树形电路（4 轮，NSYM=4）。

寄存器：
  S: q0..q15（4 个 syndrome）
  C: q16..q31（4 个系数，C[0]=1 固定）
  B: q32..q47（4 个）
  b: q48..q51
  coef: q52..q55
  T: q56..q71（乘法的 8 位结果）
  F: q72..q75（discrepancy）

结构（每轮）：
  1) d = S[i] XOR Σ_{j=1..L} C[j]·S[i-j]     ← L ≤ 2（NSYM=4）
  2) coef = d · inv(b)                        ← 域求逆（小规模：用查表？）
  3) C[j+m] ^= coef·B[j]
  4) 更新 B/b/L/m（条件）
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

def mul4_into(a, b, c):
    """c ^= a*b（16 CCX + 模约简 CX）"""
    L=[]
    for i in range(4):
        for j in range(4):
            L.append(f'CCX {b[i]} {a[j]} {c[i+j]}')
    for k in reversed(range(4)):
        L.append(f'CX {c[4+k]} {c[k]}')
        if k+1<4: L.append(f'CX {c[4+k]} {c[k+1]}')
    return L

def mul4_undo(a, b, c):
    L=[]
    for k in range(4):
        if k+1<4: L.append(f'CX {c[4+k]} {c[k+1]}')
        L.append(f'CX {c[4+k]} {c[k]}')
    for i in reversed(range(4)):
        for j in reversed(range(4)):
            L.append(f'CCX {b[i]} {a[j]} {c[i+j]}')
    return L

if __name__ == '__main__':
    # 验证「一次乘加」：F ^= C[1]·S[i-1]（用固定 i=1 测试结构）
    S=[[f'q{4*k+i}' for i in range(4)] for k in range(4)]
    C=[[f'q{16+4*k+i}' for i in range(4)] for k in range(4)]
    B=[[f'q{32+4*k+i}' for i in range(4)] for k in range(4)]
    T=[f'q{56+i}' for i in range(8)]
    F=[f'q{72+i}' for i in range(4)]
    L=[]
    # F ^= C[1]*S[0]
    L += mul4_into(C[1], S[0], T)
    for i in range(4): L.append(f'CX {T[i]} {F[i]}')
    L += mul4_undo(C[1], S[0], T)
    c = km.Circuit('\n'.join(L))
    st = c.operation_statistics()
    print(f'一次乘加: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}')
    # 真值：F = C[1]*S[0]
    ok=0; tot=0
    for a in range(16):
        for b in range(16):
            tot+=1
            sim = km.Simulator(batch_size=1, debug_print=False, seed=1)
            sim.use_same_registers_as(c)
            bits=[0]*4 + [(a>>i)&1 for i in range(4)] + [0]*32
            bits=[0]*60
            for i in range(4):
                bits[16+4+i] = (a>>i)&1      # C[1]
                bits[i] = (b>>i)&1           # S[0]
            sim.write_across_shots(km.array([km.q(i) for i in range(60)]),
                                   np.array([[bool(v) for v in bits]]).T)
            sim.do(c)
            got=sum(int(np.asarray(sim.read_across_shots(km.q(72+i)))[0])<<i for i in range(4))
            if got==gm(a,b): ok+=1
    print(f'真值: {ok}/{tot} {"✓" if ok==tot else "✗"}')
