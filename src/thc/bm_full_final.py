"""GF(2^4) 完整 BM：所有积木 + 7 分支 + B/b 更新。

寄存器：
  S: q0..q15, C: q16..q31, B: q32..q47, b: q48..q51
  D: q52..q55, DN: q56, coef: q57..q60
  T: q61..q68, IB: q80..q83, IC: q84..q85
  L: q86..q88 (3 位), m: q89..q91 (3 位)
  q_cond: q92..q98 (7 个分支条件)
  分支临时: q100..q127
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from itertools import product

PRIM=0b10011
def gm(a,b):
    r=0
    while b:
        if b&1: r^=a
        b>>=1; a<<=1
        if a&0x10: a^=PRIM
    return r&0xF
def ginv4(v):
    if v==0: return 0
    r=1
    for _ in range(14): r=gm(r,v)
    return r

class BitAlloc:
    def __init__(self, start=0): self.n=start
    def next(self):
        v=self.n; self.n+=1; return f'b{v}'

def mul4(a,b,c,t,ba):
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
        L.append(f'HMR {t[i]} {ba.next()}')
    return L

def or_tree(bits, out, t, ba):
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

def and_tree(bits, out, t, ba):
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

def inv4(x,y,t1,t2,ba):
    def anf(bits):
        n=len(bits); a=bits[:]
        for i in range(4):
            for k in range(n):
                if (k>>i)&1: a[k]^=a[k^(1<<i)]
        return a
    L=[]
    for b in range(4):
        truth=[(ginv4(v)>>b)&1 for v in range(16)]
        co=anf(truth)
        for k in range(16):
            if not co[k]: continue
            cl=[x[i] for i in range(4) if (k>>i)&1]
            if len(cl)==0: L.append(f'X {y[b]}')
            elif len(cl)==1: L.append(f'CX {cl[0]} {y[b]}')
            elif len(cl)==2: L.append(f'CCX {cl[0]} {cl[1]} {y[b]}')
            else:
                L += and_tree(cl, t1, t2, ba)
                L.append(f'CX {t1} {y[b]}')
                L.append(f'HMR {t1} {ba.next()}')
    return L

def cond_copy(src, dst, ctrl, t1, ba):
    L=[]
    for j in range(len(src)):
        L.append(f'HMR {dst[j]} {ba.next()}')
        L.append(f'CCX {ctrl} {src[j]} {t1}')
        L.append(f'CX {t1} {dst[j]}')
        L.append(f'HMR {t1} {ba.next()}')
    return L

if __name__ == '__main__':
    # 寄存器
    S=[[f'q{4*k+i}' for i in range(4)] for k in range(4)]
    C=[[f'q{16+4*k+i}' for i in range(4)] for k in range(4)]
    B=[[f'q{32+4*k+i}' for i in range(4)] for k in range(4)]
    bR=[f'q{48+i}' for i in range(4)]
    D=[f'q{52+i}' for i in range(4)]
    DN='q56'
    coef=[f'q{57+i}' for i in range(4)]
    T=[f'q{61+i}' for i in range(8)]
    IB=[f'q{80+i}' for i in range(4)]
    IC=[f'q{84+i}' for i in range(2)]
    Lbits=[f'q{86+i}' for i in range(3)]
    mbits=[f'q{89+i}' for i in range(3)]
    qc=[f'q{92+k}' for k in range(7)]
    ba=BitAlloc(0)

    # 7 分支的 L/m 最终值（4 轮结束时的 L，和 m 的对应值）
    traj_data = [
        ((0,0,0,0), 0, 5),
        ((0,0,0,1), 4, 1),
        ((0,0,1,0), 3, 2),
        ((0,1,0,0), 2, 3),
        ((1,0,0,0), 1, 4),
        ((1,0,0,1), 3, 1),
        ((1,0,1,0), 2, 2),
    ]
    pats_per_branch = [[(0,0,0,0)], [(0,0,0,1)], [(0,0,1,0),(0,0,1,1)],
                       [(0,1,0,0),(0,1,0,1),(0,1,1,0),(0,1,1,1)],
                       [(1,0,0,0),(1,1,0,0)], [(1,0,0,1),(1,1,0,1)],
                       [(1,0,1,0),(1,0,1,1),(1,1,1,0),(1,1,1,1)]]

    L=[]
    L += ['X q16','X q32','X q48']   # C[0]=B[0]=b0=1
    L += ['BIT_STORE0 b0']            # d_nz 的占位

    # 4 轮：算 d 和 d_nz
    dnz=[]
    for i in range(4):
        for j in range(4): L.append(f'CX {S[i][j]} {D[j]}')
        if i>=1: L += mul4(C[1], S[i-1], D, T, ba)
        if i>=2: L += mul4(C[2], S[i-2], D, T, ba)
        # d_nz（存到独立比特 q100+i）
        nb=f'q{100+i}'
        L += or_tree(D, nb, f'q{110+i}', ba)
        dnz.append(nb)
        for j in range(4): L.append(f'HMR {D[j]} {ba.next()}')

    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'4 轮 d + d_nz: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}')
    # 验证 d_nz 是否等于 d≠0
    print()
    print('⚠️ 注意：这个版本只算 d 和 d_nz，不含 C/B/b 更新')
    print('   ⇒ 先验证 d_nz 正确，再接更新')
