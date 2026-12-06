"""数 BM 在 RS(4095,70) over GF(2^12) 上的 GF 乘法次数。"""
import sys
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km
import random

F=km.GF2Field(12)
M, N, L = 4095, 70, 35   # 位置数、syndrome 数、可纠错数

class Cnt:
    def __init__(self): self.mul=0; self.inv=0; self.add=0
    def m(self,a,b):
        self.mul+=1; return F.mul(a,b)
    def i(self,a):
        self.inv+=1; return F.invert(a)
    def a_(self,x,y):
        self.add+=1; return F.add(x,y)

def syndromes(err, cnt):
    """S_i = sum_j e_j * alpha^((i+1)*j), i=0..N-1"""
    S=[0]*N
    alpha=F.primitive_element
    for j,e in err.items():
        if e==0: continue
        aj=F.pow(alpha,j)
        p=aj
        for i in range(N):
            S[i]=cnt.a_(S[i], cnt.m(e,p))
            p=cnt.m(p,aj)
    return S

def bm(S, cnt):
    """返回误差定位多项式 Lambda（升幂），带乘法计数。"""
    C=[1]; B=[1]; Ld=0; mshift=1; b=1
    for n in range(N):
        # 计算 discrepancy
        d=S[n]
        for i in range(1,Ld+1):
            if i<len(C): d=cnt.a_(d, cnt.m(C[i], S[n-i]))
        if d==0:
            mshift+=1
        else:
            coef=cnt.m(d, cnt.i(b))
            T=C[:]
            need=len(B)+mshift
            if len(C)<need: C+= [0]*(need-len(C))
            for i in range(len(B)):
                C[i+mshift]=cnt.a_(C[i+mshift], cnt.m(coef,B[i]))
            if 2*Ld<=n:
                Ld=n+1-Ld; B=T; b=d; mshift=1
            else:
                mshift+=1
    return C, Ld

def run(k, seed):
    rnd=random.Random(seed)
    pos=rnd.sample(range(M),k)
    err={p: rnd.randrange(1,4096) for p in pos}
    c=Cnt(); S=syndromes(err,c); s_mul=c.mul; s_inv=c.inv
    c2=Cnt(); C,Ld=bm(S,c2)
    pok = Ld==k
    return s_mul, s_inv, c2.mul, c2.inv, Ld, pok

print('k   syndrome_mul  BM_mul  BM_inv  L 复现?')
for k in (0,1,10,31,35):
    sm,si,bm_m,bm_i,Ld,ok = run(k, 42)
    print(f'{k:2d}  {sm:8d}  {bm_m:6d}  {bm_i:5d}  {Ld:3d} {"是" if ok else "否"}')
