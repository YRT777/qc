"""4 轮完整 BM（GF(2^4)）。

寄存器：
  S: q0..q15（4 个 syndrome）
  C: q16..q31（4 系数，各 4 位；C[0] 固定 =1）
  B: q32..q47
  b: q48..q51
  D: q52..q55
  coef: q56..q59
  IB: q60..q63（inv(b)）
  L: q64..q66（3 位）
  M: q67..q69（3 位）
  T: q70..q77
  临时: q78..q127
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
def ginv(v):
    if v==0: return 0
    r=1
    for _ in range(14): r=gm(r,v)
    return r

class BA:
    def __init__(self,s=0): self.n=s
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

def and_chain(bits,out,t,ba):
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

def or_chain(bits,out,t,ba):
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

def inv4(x,y,t1,t2,ba):
    def anf(bits):
        n=len(bits); a=bits[:]
        for i in range(4):
            for k in range(n):
                if (k>>i)&1: a[k]^=a[k^(1<<i)]
        return a
    L=[]
    for b in range(4):
        truth=[(ginv(v)>>b)&1 for v in range(16)]
        co=anf(truth)
        for k in range(16):
            if not co[k]: continue
            cl=[x[i] for i in range(4) if (k>>i)&1]
            if len(cl)==0: L.append(f'X {y[b]}')
            elif len(cl)==1: L.append(f'CX {cl[0]} {y[b]}')
            elif len(cl)==2: L.append(f'CCX {cl[0]} {cl[1]} {y[b]}')
            else:
                L += and_chain(cl,t1,t2,ba)
                L.append(f'CX {t1} {y[b]}')
                L.append(f'HMR {t1} {ba.next()}')
    return L

def cond_mul4_add(coef, B, C, ctrl, gB, t, ba):
    """条件 C ^= coef·B"""
    L=[]
    for i in range(4):
        L.append(f'CCX {ctrl} {B[i]} {gB[i]}')
    L += mul4(coef, gB, C, t, ba)
    for i in range(4):
        L.append(f'HMR {gB[i]} {ba.next()}')
    return L

if __name__ == '__main__':
    S=[[f'q{4*k+i}' for i in range(4)] for k in range(4)]
    C=[[f'q{16+4*k+i}' for i in range(4)] for k in range(4)]
    B=[[f'q{32+4*k+i}' for i in range(4)] for k in range(4)]
    bR=[f'q{48+i}' for i in range(4)]
    D=[f'q{52+i}' for i in range(4)]
    coef=[f'q{56+i}' for i in range(4)]
    IB=[f'q{60+i}' for i in range(4)]
    Lb=[f'q{64+i}' for i in range(3)]
    Mb=[f'q{67+i}' for i in range(3)]
    T=[f'q{70+i}' for i in range(8)]
    gB=[f'q{78+i}' for i in range(4)]
    DN='q82'
    REPL='q83'    # replace 条件
    TMP='q84'
    ba=BA(0)

    L=[]
    L.append('X q16')   # C[0]=1
    L.append('X q32')   # B[0]=1
    L.append('X q48')   # b=1
    print('寄存器规划完成')
    print('⇒ 4 轮组装是「大工程」，我先输出规划，下一步写组装')
