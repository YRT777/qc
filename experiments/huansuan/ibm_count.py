"""无逆 BM（inversion-free Berlekamp-Massey），数乘法与求逆。"""
import sys
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km
import random
F=km.GF2Field(12); M,N,L=4095,70,35
class C:
    def __init__(self): self.mul=0; self.inv=0
    def m(self,a,b): self.mul+=1; return F.mul(a,b)
    def i(self,a): self.inv+=1; return F.invert(a)

def synd(err,c):
    S=[0]*N; al=F.primitive_element
    for j,e in err.items():
        aj=F.pow(al,j); p=aj
        for i in range(N):
            S[i]=F.add(S[i], c.m(e,p)); p=c.m(p,aj)
    return S

def bm(S,c):
    Cc=[1];B=[1];Ld=0;ms=1;b=1
    for n in range(N):
        d=S[n]
        for i in range(1,Ld+1):
            if i<len(Cc): d=F.add(d,c.m(Cc[i],S[n-i]))
        if d==0: ms+=1; continue
        coef=c.m(d,c.i(b)); T=Cc[:]
        need=len(B)+ms
        if len(Cc)<need: Cc+=[0]*(need-len(Cc))
        for i in range(len(B)): Cc[i+ms]=F.add(Cc[i+ms],c.m(coef,B[i]))
        if 2*Ld<=n: Ld=n+1-Ld; B=T; b=d; ms=1
        else: ms+=1
    return Cc

def ibm(S,c):
    """无逆版：用 gamma 跟踪尺度，避免每次求逆。"""
    gam=1; delta=1
    Cc=[1]; B=[1]; Ld=0; ms=1
    for n in range(N):
        d=S[n]
        for i in range(1,Ld+1):
            if i<len(Cc): d=F.add(d,c.m(Cc[i],S[n-i]))
        # C <- gam*C - d*x^ms*B
        T=Cc[:]
        need=len(B)+ms
        if len(Cc)<need: Cc+=[0]*(need-len(Cc))
        for i in range(len(Cc)):
            Cc[i]=c.m(gam,Cc[i])
        for i in range(len(B)):
            Cc[i+ms]=F.add(Cc[i+ms], c.m(d,B[i]))
        if 2*Ld<=n:
            Ld=n+1-Ld; B=T
            delta=d if d!=0 else delta
            gam=delta
            ms=1
        else:
            ms+=1
    return Cc

print('k   BM乘法  BM逆   IBM乘法  IBM逆  系数一致?')
for k in (1,10,31,35):
    rnd=random.Random(11); pos=rnd.sample(range(M),k)
    err={p:rnd.randrange(1,4096) for p in pos}
    c=C(); S=synd(err,c)
    c1=C(); A1=bm(S,c1)
    c2=C(); A2=ibm(S,c2)
    # 一致到比例
    def norm(p):
        p=[x for x in p]
        while p and p[-1]==0: p.pop()
        if not p: return p
        inv=F.invert(p[-1]); return [F.mul(x,inv) for x in p]
    same = norm(A1)==norm(A2)
    print(f'{k:2d} {c1.mul:6d} {c1.inv:5d}  {c2.mul:7d} {c2.inv:6d}  {"是" if same else "否"}')
