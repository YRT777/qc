"""GF(2^4) 的 4 轮 BM 电路（含条件）。

简化：L ≤ 2（NSYM=4），所以：
  d = S[i] ^ C[1]·S[i-1] ^ C[2]·S[i-2]（当 L≥2）
  条件：d≠0 时才更新

用 PUSH_CONDITION / POP_CONDITION 做条件。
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

def mul4(a, b, c, t, clear=True):
    L=[]
    for i in range(4):
        for j in range(4):
            L.append(f'CCX {b[i]} {a[j]} {t[i+j]}')
    for k in reversed(range(4)):
        L.append(f'CX {t[4+k]} {t[k]}')
        if k+1<4: L.append(f'CX {t[4+k]} {t[k+1]}')
    for i in range(4):
        L.append(f'CX {t[i]} {c[i]}')
    if clear:
        for i in range(8):
            L.append(f'HMR {t[i]} b{i}')
    return L

if __name__ == '__main__':
    # 寄存器规划
    S = [[f'q{4*k+i}' for i in range(4)] for k in range(4)]     # q0..q15
    C = [[f'q{16+4*k+i}' for i in range(4)] for k in range(4)]   # q16..q31
    B = [[f'q{32+4*k+i}' for i in range(4)] for k in range(4)]   # q32..q47
    b_reg = [f'q{48+i}' for i in range(4)]                       # q48..q51
    D = [f'q{52+i}' for i in range(4)]                           # q52..q55
    coef = [f'q{56+i}' for i in range(4)]                        # q56..q59
    T = [f'q{60+i}' for i in range(8)]                           # q60..q67

    L=[]
    # 初始化：C[0]=1, B[0]=1, b=1
    L.append('X q16'); L.append('X q32')
    L.append('X q48')

    # 4 轮
    for i in range(4):
        # d = S[i]（先复制）
        for j in range(4):
            L.append(f'CX {S[i][j]} {D[j]}')
        # d ^= C[1]·S[i-1]（若 i>=1）
        if i >= 1:
            L += mul4(C[1], S[i-1], D, T)
        # d ^= C[2]·S[i-2]（若 i>=2）
        if i >= 2:
            L += mul4(C[2], S[i-2], D, T)
        # 每轮结束清 D（HMR）
        for j in range(4):
            L.append(f'HMR {D[j]} b{20+i*4+j}')

    c = km.Circuit('\n'.join(L))
    st = c.operation_statistics()
    print(f'4 轮 discrepancy 链: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}')
    # 验证：d 是否等于经典 BM 的 discrepancy
    def bm_d(synd, i, C_list, L_):
        d=synd[i]
        for j in range(1, L_+1):
            if j<len(C_list): d ^= gm(C_list[j], synd[i-j])
        return d
    # 手工：假设 i=3, C=[1,c1,c2], L=2
    ok=0; tot=0
    for c1 in range(16):
        for c2 in range(16):
            for s0 in range(16):
                for s1 in range(16):
                    # 只测 i=2（d = S[2] ^ C[1]·S[1] ^ C[2]·S[0]）
                    s2 = 0
                    tot+=1
                    sim = km.Simulator(batch_size=1, debug_print=False, seed=1)
                    sim.use_same_registers_as(c)
                    bits=[0]*68
                    for j in range(4):
                        bits[16+j] = 1 if j==0 else 0      # C[0]=1
                        bits[20+j] = (c1>>j)&1
                        bits[24+j] = (c2>>j)&1
                        bits[j] = (s0>>j)&1
                        bits[4+j] = (s1>>j)&1
                        bits[8+j] = (s2>>j)&1
                    sim.write_across_shots(km.array([km.q(i) for i in range(68)]),
                                           np.array([[bool(v) for v in bits]]).T)
                    sim.do(c)
                    got=sum(int(np.asarray(sim.read_across_shots(km.q(52+j)))[0])<<j for j in range(4))
                    exp = s2 ^ gm(c1,s1) ^ gm(c2,s0)
                    if got==exp: ok+=1
                    if tot>=500: break
                if tot>=500: break
            if tot>=500: break
        if tot>=500: break
    print(f'discrepancy 真值: {ok}/{tot} {"✓" if ok==tot else "✗"}')
