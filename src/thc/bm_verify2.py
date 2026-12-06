"""修正版逐轮逻辑：先存 C_old，再更新 C，再 B ← C_old。"""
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

def bm_classic(synd, n=4):
    C=[1]; B=[1]; L=0; m=1; b=1
    for i in range(n):
        d=synd[i]
        for j in range(1,L+1):
            if j<len(C): d^=gm(C[j],synd[i-j])
        if d==0:
            m+=1
        elif 2*L<=i:
            T=C[:]
            coef=gm(d,ginv(b))
            need=len(B)+m
            while len(C)<need: C.append(0)
            for j in range(len(B)): C[j+m]^=gm(coef,B[j])
            L=i+1-L; B=T; b=d; m=1
        else:
            coef=gm(d,ginv(b))
            need=len(B)+m
            while len(C)<need: C.append(0)
            for j in range(len(B)): C[j+m]^=gm(coef,B[j])
            m+=1
    return C, L

def bm_roundwise_fixed(synd, n=4):
    """修正：先存 C_old，再更新 C，再条件替换 B"""
    C=[1]; B=[1]; L=0; m=1; b=1
    for i in range(n):
        d=synd[i]
        for j in range(1,L+1):
            if j<len(C): d^=gm(C[j],synd[i-j])
        d_nz = 1 if d!=0 else 0
        # ✅ 先存 C_old
        C_old = C[:]
        coef=gm(d,ginv(b))
        # C 更新（条件 d_nz）
        if d_nz:
            need=len(B)+m
            while len(C)<need: C.append(0)
            for j in range(len(B)): C[j+m]^=gm(coef,B[j])
        # 分支
        replace = d_nz and (2*L<=i)
        if replace:
            B = C_old[:]      # ✅ 用 C_old
            L = i+1-L; b = d; m = 1
        else:
            m += 1
    return C, L

if __name__ == '__main__':
    rng=np.random.default_rng(0)
    ok=0; tot=100
    for _ in range(tot):
        synd=[int(v) for v in rng.integers(1,16,4)]
        C1,L1=bm_classic(synd)
        C2,L2=bm_roundwise_fixed(synd)
        n=max(len(C1),len(C2))
        c1=C1+[0]*(n-len(C1)); c2=C2+[0]*(n-len(C2))
        if c1==c2 and L1==L2: ok+=1
    print(f'修正后逐轮 vs 经典: {ok}/{tot}')
