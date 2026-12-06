"""BM 生成器 v2：接入 inv4 + 7 分支。

关键：coef = d · inv(b)
  - 先算 inv(b)（查表）
  - 再算 coef = d · inv(b)（mul4）
  - 再 C[j+m] ^= coef·B[j]（mul4，条件 d≠0）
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

class BitAlloc:
    def __init__(self, start=0): self.n = start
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

def inv4_table(x, y, t1, t2, ba, ginv_fn):
    """查表求逆：对 4 个输出的每一位 ANF 展开"""
    def anf(bits):
        n=len(bits); a=bits[:]
        for i in range(4):
            for k in range(n):
                if (k>>i)&1: a[k]^=a[k^(1<<i)]
        return a
    L=[]
    for b in range(4):
        truth=[(ginv_fn(v)>>b)&1 for v in range(16)]
        coef=anf(truth)
        for k in range(16):
            if not coef[k]: continue
            cl=[x[i] for i in range(4) if (k>>i)&1]
            if len(cl)==0: L.append(f'X {y[b]}')
            elif len(cl)==1: L.append(f'CX {cl[0]} {y[b]}')
            elif len(cl)==2: L.append(f'CCX {cl[0]} {cl[1]} {y[b]}')
            else:
                # 多输入 AND（链式 + HMR）
                L.append(f'CCX {cl[0]} {cl[1]} {t1}')
                for j in range(2, len(cl)):
                    L.append(f'CCX {t1} {cl[j]} {t2}')
                    L.append(f'HMR {t1} {ba.next()}')
                    L.append(f'CX {t2} {t1}')
                    L.append(f'HMR {t2} {ba.next()}')
                L.append(f'CX {t1} {y[b]}')
                L.append(f'HMR {t1} {ba.next()}')
    return L

def ginv4(v):
    if v==0: return 0
    r=1
    for _ in range(14): r=gm(r,v)
    return r

if __name__ == '__main__':
    S=[[f'q{4*k+i}' for i in range(4)] for k in range(4)]
    C=[[f'q{16+4*k+i}' for i in range(4)] for k in range(4)]
    B=[[f'q{32+4*k+i}' for i in range(4)] for k in range(4)]
    bR=[f'q{48+i}' for i in range(4)]
    D=[f'q{52+i}' for i in range(4)]
    coef=[f'q{57+i}' for i in range(4)]
    T=[f'q{61+i}' for i in range(8)]
    IB=[f'q{80+i}' for i in range(4)]   # inv(b)
    IC=[f'q{84+i}' for i in range(4)]   # 临时
    ba=BitAlloc(0)
    L=[]
    L.append('X q16'); L.append('X q32'); L.append('X q48')
    for i in range(4):
        for j in range(4): L.append(f'CX {S[i][j]} {D[j]}')
        if i>=1: L += mul4(C[1], S[i-1], D, T, ba)
        if i>=2: L += mul4(C[2], S[i-2], D, T, ba)
        # inv(b) → IB
        L += inv4_table(bR, IB, IC[0], IC[1], ba, ginv4)
        # coef = d · IB → coef
        L += mul4(D, IB, coef, T, ba)
        # C[2] ^= coef·B[1]
        L += mul4(coef, B[1], C[2], T, ba)
        for j in range(4): L.append(f'HMR {D[j]} {ba.next()}')
        # 清 IB, coef
        for j in range(4):
            L.append(f'HMR {IB[j]} {ba.next()}')
            L.append(f'HMR {coef[j]} {ba.next()}')
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'BM v2（含 inv+coef）: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}, bits={c.num_bits}')
    print('预期 T：4×(32+22+16+16) = %d' % (4*(32+22+16+16)))
