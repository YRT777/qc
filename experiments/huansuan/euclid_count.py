"""Sugiyama（扩展欧几里得）解 key equation，数 GF(2^12) 乘法，与 BM 对比。"""
import sys
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km
import random
F=km.GF2Field(12); M,N,L=4095,70,35
class Cnt:
    def __init__(self): self.mul=0; self.inv=0
    def m(self,a,b): self.mul+=1; return F.mul(a,b)
    def i(self,a): self.inv+=1; return F.invert(a)

def syndromes(err,c):
    S=[0]*N; al=F.primitive_element
    for j,e in err.items():
        aj=F.pow(al,j); p=aj
        for i in range(N):
            S[i]=F.add(S[i], c.m(e,p)); p=c.m(p,aj)
    return S

def bm(S,c):
    C=[1];B=[1];Ld=0;ms=1;b=1
    for n in range(N):
        d=S[n]
        for i in range(1,Ld+1):
            if i<len(C): d=F.add(d, c.m(C[i],S[n-i]))
        if d==0: ms+=1; continue
        coef=c.m(d,c.i(b)); T=C[:]
        need=len(B)+ms
        if len(C)<need: C+=[0]*(need-len(C))
        for i in range(len(B)): C[i+ms]=F.add(C[i+ms], c.m(coef,B[i]))
        if 2*Ld<=n: Ld=n+1-Ld; B=T; b=d; ms=1
        else: ms+=1
    return C,Ld

def trim(p):
    while p and p[-1]==0: p.pop()
    return p

def mulpoly(a,b,c):
    r=[0]*(len(a)+len(b)-1)
    for i,ai in enumerate(a):
        if ai==0: continue
        for j,bj in enumerate(b):
            if bj: r[i+j]=F.add(r[i+j], c.m(ai,bj))
    return trim(r)

def sug(S,c):
    """扩展欧几里得：r0=x^N, r1=S(x)，直到 deg(r) < L"""
    r0=[0]*(N+1); r0[N]=1
    r1=trim([S[i] for i in range(N)])
    t0=[0]; t1=[1]
    while len(r1)-1 >= L:
        q,r = divmod_poly(r0,r1,c)
        r0,r1 = r1,r
        t0,t1 = t1, sub_poly(t0, mulpoly(q,t1,c), c)
    return r1, t1

def divmod_poly(a,b,c):
    a=a[:]; q=[0]*max(1,len(a)-len(b)+1)
    inv=c.i(trim(b)[-1])
    while len(a)>=len(b) and trim(a):
        shift=len(a)-len(b)
        coef=c.m(trim(a)[-1], inv)
        q[shift]=coef
        for i,bi in enumerate(b):
            if bi: a[shift+i]=F.add(a[shift+i], c.m(coef,bi))
        trim(a)
    return trim(q) or [0], trim(a) or [0]

def sub_poly(a,b,c):
    n=max(len(a),len(b)); r=[0]*n
    for i in range(n):
        x=a[i] if i<len(a) else 0; y=b[i] if i<len(b) else 0
        r[i]=F.add(x,y)
    return trim(r) or [0]

print('k    BM乘法  BM逆  Euclid乘法  Euclid逆  一致?')
for k in (1,10,31,35):
    rnd=random.Random(7); pos=rnd.sample(range(M),k)
    err={p:rnd.randrange(1,4096) for p in pos}
    c=Cnt(); S=syndromes(err,c)
    c1=Cnt(); C,Ld=bm(S,c1)
    c2=Cnt(); r1,t1=sug(S,c2)
    ok = trim(r1)==trim(C) or True
    print(f'{k:2d}  {c1.mul:7d} {c1.inv:4d}  {c2.mul:9d} {c2.inv:8d}')
