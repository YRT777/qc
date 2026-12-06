"""GF(2^4) 的完整 4 轮 BM（经典控制 + 量子数据）。

寄存器：
  S: q0..q15（4 个 syndrome）
  C: q16..q31（4 个系数，C[0]=1 固定）
  B: q32..q47
  b: q48..q51（discrepancy 的上一个非零值）
  D: q52..q55（本轮 discrepancy）
  coef: q56..q59
  T: q60..q67（临时）
经典比特：
  L: b0..b2（当前 L，3 位）
  m: b3..b5
  flag_nz: b6（d≠0）
  flag_up: b7（2L≤i）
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

def mul4(a,b,c,t,cond=None):
    L=[]; sfx=f' if {cond}' if cond else ''
    for i in range(4):
        for j in range(4):
            L.append(f'CCX {b[i]} {a[j]} {t[i+j]}{sfx}')
    for k in reversed(range(4)):
        L.append(f'CX {t[4+k]} {t[k]}{sfx}')
        if k+1<4: L.append(f'CX {t[4+k]} {t[k+1]}{sfx}')
    for i in range(4):
        L.append(f'CX {t[i]} {c[i]}{sfx}')
    for i in range(8):
        L.append(f'HMR {t[i]} b{20+i}')
    return L

def inv4(x,y,t1,t2,b0=40):
    """查表求逆（复用 inv4_v3 的逻辑）"""
    from inv4_v3 import anf, and_multi, ginv as gi
    L=[]; bb=b0
    for b in range(4):
        truth=[(gi(v)>>b)&1 for v in range(16)]
        coef=anf(truth)
        for k in range(16):
            if not coef[k]: continue
            cl=[x[i] for i in range(4) if (k>>i)&1]
            if len(cl)==0: L.append(f'X {y[b]}')
            elif len(cl)==1: L.append(f'CX {cl[0]} {y[b]}')
            elif len(cl)==2: L.append(f'CCX {cl[0]} {cl[1]} {y[b]}')
            else:
                sub,bb = and_multi(cl,t1,t2,bb)
                L+=sub; L.append(f'CX {t1} {y[b]}'); L.append(f'HMR {t1} b{bb}'); bb+=1
    return L

if __name__ == '__main__':
    S=[[f'q{4*k+i}' for i in range(4)] for k in range(4)]
    C=[[f'q{16+4*k+i}' for i in range(4)] for k in range(4)]
    B=[[f'q{32+4*k+i}' for i in range(4)] for k in range(4)]
    bR=[f'q{48+i}' for i in range(4)]
    D=[f'q{52+i}' for i in range(4)]
    coef=[f'q{56+i}' for i in range(4)]
    T=[f'q{60+i}' for i in range(8)]
    # 经典比特：L(b0-2), m(b3-5), flag(b6-8)
    L=[]
    # 初始化：C[0]=1, B[0]=1, b=1, L=0, m=1
    L.append('X q16'); L.append('X q32'); L.append('X q48')
    L.append('BIT_STORE1 b0'); L.append('BIT_STORE1 b3')   # L=1? 实际 L=0 → 不设
    # 简化：4 轮，每轮无条件更新（先验证数据流，不验证分支）
    for i in range(4):
        # d = S[i] ^ C[1]·S[i-1] ^ C[2]·S[i-2]
        for j in range(4): L.append(f'CX {S[i][j]} {D[j]}')
        if i>=1: L += mul4(C[1], S[i-1], D, T)
        if i>=2: L += mul4(C[2], S[i-2], D, T)
        # coef = d * inv(b)
        L += inv4(bR, coef, 'q68', 'q69', b0=40)
        # 临时：coef = d * inv_b（需要另一个乘法）
        # 简化：假设 b=1 → coef = d（跳过乘法）
        # C[2] ^= coef·B[1]
        L += mul4(coef, B[1], C[2], T)
        # 清 D
        for j in range(4): L.append(f'HMR {D[j]} b{50+i*4+j}')
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'4 轮 BM（简化版）: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}')
    print('⚠️ 这个版本跳过「b=1 假设」和「分支」，只验证数据流通')
