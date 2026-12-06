"""对比两种无逆 BM 约定，找出与标准 BM 一致的那套。"""
import sys
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km
F=km.GF2Field(4)

def syn(err,N,al):
    return [__import__('functools').reduce(lambda a,b:a^b,[F.mul(e,F.pow(al,(i+1)*j)) for j,e in err.items()],0) for i in range(N)]

def bm(S,N):
    C=[1];B=[1];L=0;m=1;b=1
    for n in range(N):
        d=S[n]
        for i in range(1,L+1):
            if i<len(C): d^=F.mul(C[i],S[n-i])
        if d==0: m+=1; continue
        coef=F.mul(d,F.invert(b)); T=C[:]
        if len(C)<len(B)+m: C+=[0]*(len(B)+m-len(C))
        for i in range(len(B)): C[i+m]^=F.mul(coef,B[i])
        if 2*L<=n: L=n+1-L;B=T;b=d;m=1
        else: m+=1
    return C

def ibm_v2(S,N):
    """Sarwate-Morrison：m 从 -1 起，位移 x^(m+1)，L 更新时 m 归 0。"""
    Lam=[1];Bn=[1];gam=1;L=0;m=-1
    for n in range(N):
        d=S[n]
        for i in range(1,L+1):
            if i<len(Lam): d^=F.mul(Lam[i],S[n-i])
        if d==0: m+=1; continue
        T=Lam[:]
        sh=m+1
        if len(Lam)<len(Bn)+sh: Lam+=[0]*(len(Bn)+sh-len(Lam))
        Lam=[F.mul(gam,x) for x in T]+[0]*(len(Lam)-len(T))
        for i in range(len(Bn)): Lam[i+sh]^=F.mul(d,Bn[i])
        if 2*L<=n: L=n+1-L; Bn=T; gam=d; m=0
        else: m+=1
    return Lam

def norm(p):
    p=list(p)
    while p and p[-1]==0: p.pop()
    if not p: return p
    inv=F.invert(p[-1]); return [F.mul(x,inv) for x in p]

al=F.primitive_element
cases=[{1:3,4:7},{0:5},{2:9,3:1,5:4},{},{1:1,2:2,3:3}]
for err in cases:
    S=syn(err,6,al)
    A=norm(bm(S,6)); B=norm(ibm_v2(S,6))
    print(f'err={err}  BM={A}  IBMv2={B}  {"一致" if A==B else "不一致"}')
