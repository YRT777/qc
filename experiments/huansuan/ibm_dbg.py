"""小域上调通无逆 BM，再放大到 GF(2^12)。"""
import sys
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km
F=km.GF2Field(4)   # GF(16)，方便手算

def syn(err, N, al):
    S=[0]*N; p=1
    for i in range(N):
        s=0
        for j,e in err.items():
            s ^= F.mul(e, F.pow(al,(i+1)*j))
        S[i]=s
    return S

def bm(S,N):
    C=[1];B=[1];L=0;m=1;b=1
    for n in range(N):
        d=S[n]
        for i in range(1,L+1):
            if i<len(C): d^=F.mul(C[i],S[n-i])
        if d==0: m+=1; continue
        coef=F.mul(d,F.invert(b)); T=C[:]
        if len(C)<len(B)+m: C+= [0]*(len(B)+m-len(C))
        for i in range(len(B)): C[i+m]^=F.mul(coef,B[i])
        if 2*L<=n: L=n+1-L; B=T; b=d; m=1
        else: m+=1
    return C,L

def ibm(S,N,verbose=False):
    Lam=[1];Bn=[1];gam=1;L=0;m=1
    for n in range(N):
        d=S[n]
        for i in range(1,L+1):
            if i<len(Lam): d^=F.mul(Lam[i],S[n-i])
        if verbose: print(f' n={n} d={d} L={L} m={m} gam={gam} Lam={Lam}')
        if d==0: m+=1; continue
        T=Lam[:]
        if len(Lam)<len(Bn)+m: Lam+=[0]*(len(Bn)+m-len(Lam))
        Lam=[F.mul(gam,x) for x in T]+[0]*(len(Lam)-len(T))
        for i in range(len(Bn)): Lam[i+m]^=F.mul(d,Bn[i])
        if 2*L<=n: L=n+1-L; Bn=T; gam=d; m=1
        else: m+=1
    return Lam,L

# 构造一个小例子：GF(16)，2 个错误
al=F.primitive_element
err={1:3, 4:7}
S=syn(err,6,al)
print('syndromes', S)
C,L=bm(S,6); print('BM  ', C, 'L=',L)
Lm,L2=ibm(S,6,verbose=True); print('IBM ', Lm, 'L=',L2)
def norm(p):
    p=list(p)
    while p and p[-1]==0: p.pop()
    if not p: return p
    inv=F.invert(p[-1]); return [F.mul(x,inv) for x in p]
print('归一后相等?', norm(C)==norm(Lm))
print('BM 归一', norm(C)); print('IBM 归一', norm(Lm))
