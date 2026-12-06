"""无逆 BM 修正版：gamma 只在 L 更新时改变；与 BM 逐系数对齐验证。"""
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
    Lam=[1]; Bn=[1]; gam=1; Ld=0; ms=1
    for n in range(N):
        d=S[n]
        for i in range(1,Ld+1):
            if i<len(Lam): d=F.add(d,c.m(Lam[i],S[n-i]))
        if d==0:
            ms+=1; continue
        T=Lam[:]
        # Lam <- gam*Lam - d*x^ms*B
        reflen=len(Bn)+ms
        if len(Lam)<reflen: Lam+=[0]*(reflen-len(Lam))
        scaled=[c.m(gam,x) for x in T]+[0]*(len(Lam)-len(T))
        for i in range(len(Bn)):
            scaled[i+ms]=F.add(scaled[i+ms], c.m(d,Bn[i]))
        Lam=scaled
        if 2*Ld<=n:
            Ld=n+1-Ld; Bn=T; gam=d; ms=1
        else:
            ms+=1
    return Lam

def norm(p):
    p=list(p)
    while p and p[-1]==0: p.pop()
    if not p: return p
    inv=F.invert(p[-1]); return [F.mul(x,inv) for x in p]

print('k   BM乘法/逆     IBM乘法/逆     系数一致?')
for k in (1,10,31,35):
    rnd=random.Random(11); pos=rnd.sample(range(M),k)
    err={p:rnd.randrange(1,4096) for p in pos}
    c=C(); S=synd(err,c)
    c1=C(); A1=bm(S,c1)
    c2=C(); A2=ibm(S,c2)
    same = norm(A1)==norm(A2)
    print(f'{k:2d}  {c1.mul:5d}/{c1.inv:3d}   {c2.mul:6d}/{c2.inv:3d}   {"是" if same else "否"}')
