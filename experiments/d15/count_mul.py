"""数 BM 的乘法次数（内联计数版，逻辑与 bm_classic.bm 一致）。"""
import sys, random
sys.path.insert(0,'experiments/d15')
import kickmix as km

def bm_counted(syn, n_syn, F):
    mul=div=0
    sigma=[1]; prev=[1]; L=0; m=1; b=1
    for r in range(n_syn):
        d=syn[r]
        for i in range(1,L+1):
            if i<len(sigma):
                d=F.add(d,F.mul(sigma[i],syn[r-i])); mul+=1
        if d==0:
            m+=1
        else:
            coef=F.div(d,b); div+=1; mul+=1
            t=sigma[:]+[0]*max(0,len(prev)+m-len(sigma))
            for i,p in enumerate(prev):
                t[i+m]=F.add(t[i+m],F.mul(coef,p)); mul+=1
            if 2*L<=r: L=r+1-L; prev=sigma[:]; b=d; m=1
            else: m+=1
            sigma=t
    return sigma[:L+1], mul, div, L

def run(deg=12,n=4095,k=70,weight=31,seed=1):
    F=km.GF2Field(deg); rng=random.Random(seed)
    err=[0]*n
    for p in rng.sample(range(n),weight): err[p]=rng.randrange(1,1<<deg)
    alpha=2; pw=[1]
    for _ in range(n): pw.append(F.mul(pw[-1],alpha))
    syn=[]
    for j in range(k):
        s=0
        for i in range(n):
            if err[i]: s=F.add(s,F.mul(err[i],pw[(i*j)%n]))
        syn.append(s)
    sigma,mul,div,L=bm_counted(syn,k,F)
    return mul,div,L

if __name__=='__main__':
    for s in (1,2,3):
        mul,div,L=run(seed=s)
        print(f'seed {s}: BM 乘法 {mul}（其中除法 {div} 次），最终 L={L}，误差重量 31')
