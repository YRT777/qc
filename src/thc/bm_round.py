"""一轮完整 BM 的电路（含 m 选择 + C 条件更新 + B/b/L/m 更新）。

一轮的步骤：
  1) d = discrepancy（用当轮 C）
  2) d_nz = OR(d)
  3) coef = d · inv(b)
  4) 条件 d_nz: C[m+j] ^= coef·B[j]    （m ∈ {1,2} → 两个条件块）
  5) 条件 replace: B ← C_old, b ← d, L ← i+1-L, m ← 1
  6) 条件 retain/zero: m ← m+1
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
def ginv4(v):
    if v==0: return 0
    r=1
    for _ in range(14): r=gm(r,v)
    return r

class BitAlloc:
    def __init__(self, start=0): self.n=start
    def next(self):
        v=self.n; self.n+=1; return f'b{v}'

def mul4_cond(a,b,c,t,ctrl,ba):
    """c ^= a*b，条件 ctrl（量子）。用「每门 CCX ctrl ... 临时 + CX」"""
    L=[]
    for i in range(4):
        for j in range(4):
            # t2 = ctrl & b[i]
            L.append(f'CCX {ctrl} {b[i]} {t[6]}')
            # t3 = t2 & a[j]
            L.append(f'CCX {t[6]} {a[j]} {t[7]}')
            L.append(f'CX {t[7]} {t[i+j]}')
            L.append(f'HMR {t[6]} {ba.next()}')
            L.append(f'HMR {t[7]} {ba.next()}')
    return L

if __name__ == '__main__':
    print('⚠️ 设计问题：')
    print('  「条件 C 更新」的每个门要「ctrl & b[i] & a[j]」（3 输入）')
    print('  ⇒ 每门 2 个 CCX（4 T）→ 16 门 = 64 T/轮（不是 32）')
    print()
    print('★ 更省的做法：先算「条件乘积」再累加')
    print('  t1 = ctrl & b[i]            （1 CCX/位，共 4 个）')
    print('  然后 t1 当「门控的 b」用（替换 b）')
    print('  ⇒ C ^= coef·t1（无条件 mul4，16 T）')
    print('  ⇒ 总 = 4（条件化 b）+ 16（mul4）= 20 T/轮')
    print()
    print('⇒ 这是「预条件化输入」技巧：把条件吸收到一个操作数里')
