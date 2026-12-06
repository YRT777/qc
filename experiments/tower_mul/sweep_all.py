import importlib.util, random, itertools
import numpy as np
M=12
def pmul(a,b,mod=(1<<M)-1,m=M):
    r=0
    while b:
        if b&1: r^=a
        b>>=1; a<<=1
        if a>>m&1: a^=mod|(1<<m)
    return r&((1<<m)-1)
A=[]; cur=2
for i in range(M): A.append(cur); cur=pmul(cur,cur)
def inv_gf2(Mx):
    n=len(Mx); R=[[(Mx[i]>>j)&1 for j in range(n)]+[1 if i==j else 0 for j in range(n)] for i in range(n)]
    for c in range(n):
        p=next((r for r in range(c,n) if R[r][c]),None)
        if p is None: return None
        R[c],R[p]=R[p],R[c]
        for r in range(n):
            if r!=c and R[r][c]: R[r]=[u^v for u,v in zip(R[r],R[c])]
    return [sum(R[i][n+j]<<j for j in range(n)) for i in range(n)]
def mmul(X,Y):
    n=len(X); Yt=[sum(((Y[i]>>j)&1)<<i for i in range(n)) for j in range(n)]
    return [sum((bin(X[i]&Yt[j]).count('1')&1)<<j for j in range(n)) for i in range(n)]
Tp=[pmul(A[i],2) for i in range(M)]
Ai=inv_gf2(A)
cands={'TpAi':mmul(Tp,Ai),'AiTp':mmul(Ai,Tp)}
import kickmix as km; F=km.GF2Field(12)
def p2c(x):
    rows=[[(A[i]>>k)&1 for i in range(M)]+[(x>>k)&1] for k in range(M)]
    for c in range(M):
        p=next((r for r in range(c,M) if rows[r][c]),None)
        if p is None: return None
        rows[c],rows[p]=rows[p],rows[c]
        for r in range(M):
            if r!=c and rows[r][c]: rows[r]=[u^v for u,v in zip(rows[r],rows[c])]
    return [rows[i][M] for i in range(M)]
def c2p(c):
    r=0
    for i,b in enumerate(c):
        if b: r^=A[i]
    return r
rng=random.Random(5); pairs=[(rng.randrange(1,4096),rng.randrange(1,4096)) for _ in range(8)]
best=None
for tname,T in cands.items():
    for lam_mode in ('ji','ij'):
        lam={}
        for i in range(M):
            for j in range(M):
                r_,c_ = ((j-i)%M,(-i)%M) if lam_mode=='ji' else ((i-j)%M,i%M)
                if (T[r_]>>c_)&1: lam[(i,j)]=1
        for shift in (1,-1,0):
            ok=0
            for x,y in pairs:
                cx,cy=p2c(x),p2c(y)
                if cx is None: continue
                cc=[0]*M
                for k in range(M):
                    acc=0
                    for (i,j) in lam: acc^=cx[(i+shift*k)%M]&cy[(j+shift*k)%M]
                    cc[k]=acc
                ok+= (c2p(cc)==F.mul(x,y))
            print(f'{tname} λ={lam_mode} shift={shift:+d}: {ok}/8  非零 {len(lam)}')
            if ok==8 and len(lam)==23: best=(tname,lam_mode,shift)
print('命中:', best)
