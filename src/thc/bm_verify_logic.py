"""验证 BM 的「逐轮更新逻辑」是否等价于经典 BM（纯 Python，不走电路）。

这一步先验证「逻辑」，再验证「电路」。
如果逻辑不等价，那电路一定有错。
"""
import sys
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

def bm_classic(synd, n_rounds=4):
    C=[1]; B=[1]; L=0; m=1; b=1
    traj=[]
    for i in range(n_rounds):
        d=synd[i]
        for j in range(1,L+1):
            if j<len(C): d^=gm(C[j],synd[i-j])
        traj.append((i,d,C[:],L,m))
        if d==0:
            m+=1
        elif 2*L<=i:
            T=C[:]; coef=gm(d,ginv(b))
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
    return C, L, traj

def bm_roundwise(synd, n_rounds=4):
    """逐轮版本（和电路逻辑一致）：每轮用「当轮的 L/m/C/B/b」更新"""
    C=[1]; B=[1]; L=0; m=1; b=1
    traj=[]
    for i in range(n_rounds):
        d=synd[i]
        for j in range(1,L+1):
            if j<len(C): d^=gm(C[j],synd[i-j])
        d_nz = 1 if d!=0 else 0
        coef=gm(d,ginv(b))  # 如果 d=0，coef=0
        # C 更新（条件 d_nz）：C[m+j] ^= coef·B[j]
        if d_nz:
            need=len(B)+m
            while len(C)<need: C.append(0)
            for j in range(len(B)): C[j+m]^=gm(coef,B[j])
        # 分支
        two_l_le_i = 1 if 2*L<=i else 0
        replace = d_nz and two_l_le_i
        traj.append((i,d,C[:],L,m,replace))
        if replace:
            B=C[:]   # ⚠️ 这里要用「更新前的 C」！
            L=i+1-L; b=d; m=1
        else:
            m+=1
    return C, L, traj

if __name__ == '__main__':
    import numpy as np
    rng=np.random.default_rng(0)
    ok=0; tot=50
    for _ in range(tot):
        synd=[int(v) for v in rng.integers(1,16,4)]
        C1,L1,_=bm_classic(synd)
        C2,L2,_=bm_roundwise(synd)
        n=min(len(C1),len(C2))
        if C1[:n]==C2[:n] and L1==L2: ok+=1
    print(f'逐轮逻辑 vs 经典: {ok}/{tot}')
    if ok<tot:
        print()
        print('差异样例:')
        for _ in range(3):
            synd=[int(v) for v in rng.integers(1,16,4)]
            C1,L1,t1=bm_classic(synd)
            C2,L2,t2=bm_roundwise(synd)
            if C1!=C2 or L1!=L2:
                print(f'  synd={synd}')
                print(f'    经典: C={C1} L={L1}')
                print(f'    逐轮: C={C2} L={L2}')
                for r in t1: print(f'      经典轮{r[0]}: d={r[1]} C={r[2]} L={r[3]} m={r[4]}')
                for r in t2: print(f'      逐轮轮{r[0]}: d={r[1]} C={r[2]} L={r[3]} m={r[4]} rep={r[5]}')
                break
