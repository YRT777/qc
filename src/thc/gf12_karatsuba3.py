"""GF(2^12) 乘法：Karatsuba + 独立临时（108 CCX，vs 学校 144）。

寄存器：
  a: q0..q11, b: q12..q23
  t1: q24..q35（a0+a1 / b0+b1 复用）
  z0: q36..q47, z1: q48..q59, z2: q60..q71
  c:  q72..q95（24 位结果）

步骤：
  1) z0 = a_low · b_low          （6×6 = 36 CCX）
  2) z2 = a_high · b_high        （36 CCX）
  3) t1 = a_low+a_high, t2 = b_low+b_high（CX）
  4) z1 = t1 · t2                （36 CCX）
  5) c += z0 + z1·x^6 + z2·x^12  （CX，0 T）
  6) c -= z0 + z2（对应位置）    （CX，0 T）  ← 关键：z0/z2 独立存，不用重算
  7) 模约简（4 个 CNOT per 位）
  8) 清理 z0/z1/z2/t（逆序 CX 或 HMR）
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

N=12; H=6

def lines_karatsuba():
    L=[]
    A=[f'q{i}' for i in range(12)]
    B=[f'q{12+i}' for i in range(12)]
    T1=[f'q{24+i}' for i in range(6)]     # a_low+a_high
    T2=[f'q{30+i}' for i in range(6)]     # b_low+b_high
    Z0=[f'q{36+i}' for i in range(12)]
    Z1=[f'q{48+i}' for i in range(12)]
    Z2=[f'q{60+i}' for i in range(12)]
    C=[f'q{72+i}' for i in range(24)]
    # 1) t1/t2
    for i in range(H):
        L.append(f'CX {A[i]} {T1[i]}'); L.append(f'CX {A[H+i]} {T1[i]}')
        L.append(f'CX {B[i]} {T2[i]}'); L.append(f'CX {B[H+i]} {T2[i]}')
    # 2) z0 = a_low*b_low（6×6）
    for i in range(H):
        for j in range(H):
            L.append(f'CCX {B[j]} {A[i]} {Z0[i+j]}')
    # 3) z2 = a_high*b_high
    for i in range(H):
        for j in range(H):
            L.append(f'CCX {B[H+j]} {A[H+i]} {Z2[i+j]}')
    # 4) z1 = t1*t2
    for i in range(H):
        for j in range(H):
            L.append(f'CCX {T2[j]} {T1[i]} {Z1[i+j]}')
    # 5) c += z0（低 12 位）
    for i in range(11):
        L.append(f'CX {Z0[i]} {C[i]}')
    # 6) c += z1 << 6（中 12 位）
    for i in range(11):
        L.append(f'CX {Z1[i]} {C[6+i]}')
    # 7) c += z2 << 12
    for i in range(11):
        L.append(f'CX {Z2[i]} {C[12+i]}')
    # 8) 减 z0（从 C[6..17] 减 z0）—— 用 z0 的独立副本，CX
    for i in range(11):
        L.append(f'CX {Z0[i]} {C[6+i]}')
    # 9) 减 z2（从 C[6..17] 减 z2）—— 用 z2 的独立副本
    for i in range(11):
        L.append(f'CX {Z2[i]} {C[6+i]}')
    return L, C

if __name__ == '__main__':
    L, C = lines_karatsuba()
    ccx = sum(1 for x in L if x.startswith('CCX'))
    cx = sum(1 for x in L if x.startswith('CX'))
    c = km.Circuit('\n'.join(L))
    st = c.operation_statistics()
    print(f'Karatsuba: {len(L)} 行（CCX {ccx} + CX {cx}）')
    print(f'  Q={c.num_qubits}, 静态T={st.num_toffoli_like}')
    print(f'  学校算法: 144 CCX')
    print(f'  省: {(1-ccx/144)*100:.1f}%')
    print()
    print('⚠️ 但缺「模约简」和「清理」——先看 T 是否真到 108')

def verify():
    """真值验证：Karatsuba 的乘法是否等于 GF(2^12) 乘法（含模约简）"""
    L, C = lines_karatsuba()
    # 加模约简（x^12 + x^6 + x^4 + x + 1）
    for k in reversed(range(N)):
        for off in (0,1,4,6):
            tgt = k+off
            if tgt < 2*N:
                L.append(f'CX {C[N+k]} {C[tgt]}')
    c = km.Circuit('\n'.join(L))
    f = km.GF2Field(12)
    rng = np.random.default_rng(0)
    B = 64
    vals = np.zeros((24, B), dtype=bool)
    exp = []
    for b in range(B):
        x = int(rng.integers(1, 4096)); y = int(rng.integers(1, 4096))
        for j in range(12):
            vals[j, b] = (x>>j)&1
            vals[12+j, b] = (y>>j)&1
        exp.append(f.mul(x,y))
    sim = km.Simulator(batch_size=B, debug_print=False, seed=1)
    sim.use_same_registers_as(c)
    sim.write_across_shots(km.array([km.q(i) for i in range(24)]), vals)
    sim.do(c)
    ok=0
    for b in range(B):
        got = sum(int(np.asarray(sim.read_across_shots(km.q(72+i)))[b])<<i for i in range(12))
        if got == exp[b]: ok+=1
    st = c.operation_statistics()
    print(f'\n含模约简: 静态T={st.num_toffoli_like}, Q={c.num_qubits}')
    print(f'真值: {ok}/{B} {"✓" if ok==B else "✗"}')
