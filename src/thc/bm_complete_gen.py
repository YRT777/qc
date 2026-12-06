"""完整 BM 生成器（GF(2^4)，4 轮，含所有状态更新）。

每轮 i 的动作：
  1) d = S[i] ^ C[1]·S[i-1] ^ C[2]·S[i-2]
  2) d_nz = OR(d)
  3) inv_b = inv(b)
  4) coef = d · inv_b
  5) 条件(d_nz & m==1): C[1+j] ^= coef·B[j]
     条件(d_nz & m==2): C[2+j] ^= coef·B[j]
  6) 条件(replace): B ← C_before, b ← d, L ← i+1-L, m ← 1
  7) 条件(retain/zero): m ← m+1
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
    def __init__(self, s=0): self.n=s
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

def and_chain(bits, out, t, ba):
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

def or_chain(bits, out, t, ba):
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
                L += and_chain(cl, t1, t2, ba)
                L.append(f'CX {t1} {y[b]}')
                L.append(f'HMR {t1} {ba.next()}')
    return L

def cond_mul4(coef, B, C, ctrl, gB, t, ba):
    """条件 C ^= coef·B（仅 ctrl）"""
    L=[]
    for i in range(4):
        L.append(f'CCX {ctrl} {B[i]} {gB[i]}')
    L += mul4(coef, gB, C, t, ba)
    for i in range(4):
        L.append(f'HMR {gB[i]} {ba.next()}')
    return L

def cond_copy(src, dst, ctrl, t, ba):
    """条件 dst = src（dst 先清）"""
    L=[]
    for j in range(len(src)):
        L.append(f'HMR {dst[j]} {ba.next()}')
        L.append(f'CCX {ctrl} {src[j]} {t}')
        L.append(f'CX {t} {dst[j]}')
        L.append(f'HMR {t} {ba.next()}')
    return L

if __name__ == '__main__':
    # 这一步只写「框架 + 一轮的完整动作」，验证 1 轮
    print('完整 BM 生成器：模块已就绪')
    print()
    print('包含的组件：')
    print('  mul4 / and_chain / or_chain / inv4 / cond_mul4 / cond_copy')
    print()
    print('⇒ 下一步：组装 4 轮 + 对比经典')
