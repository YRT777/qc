"""用真实 L 序列算自研 BM 70 轮的总 T（按第 155 篇公式）。"""
import sys, random
sys.path.insert(0,'experiments/d15')
import kickmix as km
def fsum(F,v):
    s=0
    for x in v: s=F.add(s,x)
    return s
F=km.GF2Field(12); rng=random.Random(1); n=4095; k=70
w=31
pos=sorted(rng.sample(range(n), w)); err=[0]*n
for p in pos: err[p]=rng.randrange(1,4096)
pw=[1]
for _ in range(2*n): pw.append(F.mul(pw[-1],2))
S=[fsum(F,[F.mul(err[i],pw[(i*j)%n]) for i in range(n) if err[i]]) for j in range(1,k+1)]
# 复现 BM 的 L / m 轨迹
sigma=[1]; prev=[1]; L=0; m=1; b=1; seq=[]
for r in range(k):
    d=S[r]
    for i in range(1,L+1):
        if i<len(sigma): d=F.add(d,F.mul(sigma[i],S[r-i]))
    nz = 1 if d else 0
    seq.append((r, L, len(prev), nz))
    if d==0: m+=1
    else:
        coef=F.div(d,b)
        t=sigma[:]+[0]*max(0,len(prev)+m-len(sigma))
        for i,p in enumerate(prev): t[i+m]=F.add(t[i+m],F.mul(coef,p))
        if 2*L<=r: L=r+1-L; prev=sigma[:]; b=d; m=1
        else: m+=1
        sigma=t
INV, MUL, NZ = 891, 81, 24
tot=sum(nz*INV + (L+lb)*MUL + NZ for (_,L,lb,nz) in seq)
print(f'70 轮总 T（正向）: {tot:,}')
print(f'正反一对: {tot*2:,}')
print(f'ΣL={sum(L for _,L,_,_ in seq)}, Σlen(B)={sum(lb for _,_,lb,_ in seq)}, Δ≠0 的轮数={sum(nz for *_,nz in seq)}')
