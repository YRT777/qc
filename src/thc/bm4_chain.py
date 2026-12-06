"""GF(2^4) 的 4 轮 BM 乘加链（无条件版，先验证结构）。

寄存器：
  S: q0..q15（4 个 syndrome，各 4 位）
  C: q16..q31（4 个系数）
  B: q32..q47（4 个）
  b: q48..q51（discrepancy）
  d: q52..q55（本轮的 d）
  coef: q56..q59
  T: q60..q67（8 位临时，HMR 清）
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

def mul4(a, b, c, t):
    """c ^= a*b（t 是 8 位临时，用 HMR 清）"""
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
        L.append(f'HMR {t[i]} b{i}')
    return L

if __name__ == '__main__':
    # 单次乘加（验证结构）
    S0=[f'q{i}' for i in range(4)]
    C1=[f'q{20+i}' for i in range(4)]
    D=[f'q{52+i}' for i in range(4)]
    T=[f'q{60+i}' for i in range(8)]
    L = mul4(C1, S0, D, T)
    c = km.Circuit('\n'.join(L))
    st = c.operation_statistics()
    print(f'单次乘加（含 HMR 清）: {len(L)} 行, T={st.num_toffoli_like}')
    ok=0; tot=0
    for a in range(16):
        for b in range(16):
            tot+=1
            sim = km.Simulator(batch_size=1, debug_print=False, seed=1)
            sim.use_same_registers_as(c)
            bits=[0]*68
            for i in range(4):
                bits[20+i]=(a>>i)&1
                bits[i]=(b>>i)&1
            sim.write_across_shots(km.array([km.q(i) for i in range(68)]),
                                   np.array([[bool(v) for v in bits]]).T)
            sim.do(c)
            got=sum(int(np.asarray(sim.read_across_shots(km.q(52+i)))[0])<<i for i in range(4))
            t_left=sum(int(np.asarray(sim.read_across_shots(km.q(60+i)))[0])<<i for i in range(8))
            if got==gm(a,b) and t_left==0: ok+=1
    print(f'真值: {ok}/{tot} {"✓" if ok==tot else "✗"}')
    print()
    print('⇒ 若通过，说明「乘加 + HMR 清」的块可复用')
