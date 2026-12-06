"""BM 生成器（参数化，GF(2^4)，4 轮）。

寄存器表（固定）：
  S: q0..q15（4 个 syndrome，各 4 位）
  C: q16..q31（4 个系数）
  B: q32..q47
  b: q48..q51
  D: q52..q55
  DN: q56
  coef: q57..q60
  T: q61..q68
  TC: q69..q72
  临时: q73..q79

经典比特：
  b0..b9: HMR 临时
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

class BitAlloc:
    """经典比特分配器"""
    def __init__(self, start=0):
        self.n = start
    def next(self):
        v = self.n; self.n += 1
        return f'b{v}'

def mul4(a, b, c, t, ba):
    """c ^= a*b（HMR 清 t）"""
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

def or4(bits, out, t1, ba):
    """out = OR(bits)（增量法）"""
    L=[]; n=len(bits)
    if n==0: return L
    if n==1:
        L.append(f'CX {bits[0]} {out}'); return L
    L.append(f'CX {bits[0]} {out}')
    for j in range(1, n):
        L.append(f'CCX {out} {bits[j]} {t1}')
        L.append(f'CX {bits[j]} {out}')
        L.append(f'CX {t1} {out}')
        L.append(f'HMR {t1} {ba.next()}')
    return L

def cond_copy(src, dst, ctrl, t1, ba):
    """条件复制：如果 ctrl，则 dst ^= src（dst 先清 0）"""
    L=[]
    for j in range(4):
        L.append(f'HMR {dst[j]} {ba.next()}')
        L.append(f'CCX {ctrl} {src[j]} {t1}')
        L.append(f'CX {t1} {dst[j]}')
        L.append(f'HMR {t1} {ba.next()}')
    return L

def inv4(x, y, t1, t2, ba):
    """查表求逆（复用 inv4_v3 逻辑）"""
    from inv4_v3 import anf, and_multi, ginv
    L=[]
    for b in range(4):
        truth=[(ginv(v)>>b)&1 for v in range(16)]
        coef=anf(truth)
        for k in range(16):
            if not coef[k]: continue
            cl=[x[i] for i in range(4) if (k>>i)&1]
            if len(cl)==0: L.append(f'X {y[b]}')
            elif len(cl)==1: L.append(f'CX {cl[0]} {y[b]}')
            elif len(cl)==2: L.append(f'CCX {cl[0]} {cl[1]} {y[b]}')
            else:
                sub, ba = and_multi(cl, t1, t2, ba)
                L += sub
                L.append(f'CX {t1} {y[b]}')
                L.append(f'HMR {t1} {ba.next()}')
    return L, ba

if __name__ == '__main__':
    S=[[f'q{4*k+i}' for i in range(4)] for k in range(4)]
    C=[[f'q{16+4*k+i}' for i in range(4)] for k in range(4)]
    B=[[f'q{32+4*k+i}' for i in range(4)] for k in range(4)]
    bR=[f'q{48+i}' for i in range(4)]
    D=[f'q{52+i}' for i in range(4)]
    DN='q56'
    coef=[f'q{57+i}' for i in range(4)]
    T=[f'q{61+i}' for i in range(8)]
    TC='q69'; TC2='q70'
    ba=BitAlloc(0)
    L=[]
    L.append('X q16')   # C[0]=1
    L.append('X q32')   # B[0]=1
    L.append('X q48')   # b=1
    # 4 轮（简化：无条件更新，先验证数据流）
    for i in range(4):
        for j in range(4): L.append(f'CX {S[i][j]} {D[j]}')
        if i>=1: L += mul4(C[1], S[i-1], D, T, ba)
        if i>=2: L += mul4(C[2], S[i-2], D, T, ba)
        # coef = d（简化：跳过 inv）
        for j in range(4): L.append(f'CX {D[j]} {coef[j]}')
        # C[2] ^= coef·B[1]
        L += mul4(coef, B[1], C[2], T, ba)
        # 清 D
        for j in range(4): L.append(f'HMR {D[j]} {ba.next()}')
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'BM 生成器（4 轮简化）: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}, bits={c.num_bits}')
