"""无逆 BM（Sarwate 版）：用 gamma 累加器消掉除法，数乘法。"""
import sys, random
sys.path.insert(0,'experiments/d15')
import kickmix as km

def bm_classic(syn,nsyn,F):
    mul=div=0; sigma=[1]; prev=[1]; L=0; m=1; b=1
    for r in range(nsyn):
        d=syn[r]
        for i in range(1,L+1):
            if i<len(sigma): d=F.add(d,F.mul(sigma[i],syn[r-i])); mul+=1
        if d==0: m+=1
        else:
            coef=F.div(d,b); div+=1
            t=sigma[:]+[0]*max(0,len(prev)+m-len(sigma))
            for i,p in enumerate(prev): t[i+m]=F.add(t[i+m],F.mul(coef,p)); mul+=1
            if 2*L<=r: L=r+1-L; prev=sigma[:]; b=d; m=1
            else: m+=1
            sigma=t
    return sigma[:L+1],mul,div

def bm_invfree(syn,nsyn,F):
    """T(x)=gamma*sigma(x) - delta*x*b(x)，gamma 随更新漂移，不做除法。"""
    mul=0; sigma=[1]; b=[1]; L=0; gamma=1; delta=0
    for r in range(nsyn):
        d=0
        for i in range(0,min(L,len(sigma)-1)+1):
            if i<len(sigma): d=F.add(d,F.mul(sigma[i],syn[r-i])); mul+=1
        # T = gamma*sigma - d*x*b
        n= max(len(sigma), len(b)+1)
        t=[0]*n
        for i,cf in enumerate(sigma):
            t[i]=F.add(t[i],F.mul(gamma,cf)); mul+=1
        for i,cf in enumerate(b):
            t[i+1]=F.add(t[i+1],F.mul(d,cf)); mul+=1
        if d!=0 and 2*L<=r:
            L=r+1-L; b=sigma[:]; gamma=d
        else:
            # b 不变（等价于经典里的 b=d 同时 sigma 归一化，这里靠 gamma 吸收）
            pass
        sigma=t
    return sigma,mul,0

def mk(seed=1,deg=12,n=4095,k=70,w=31):
    F=km.GF2Field(deg); rng=random.Random(seed); err=[0]*n
    for p in rng.sample(range(n),w): err[p]=rng.randrange(1,1<<deg)
    pw=[1]
    for _ in range(2*n): pw.append(F.mul(pw[-1],2))
    syn=[]
    for j in range(k):
        s=0
        for i in range(n):
            if err[i]: s=F.add(s,F.mul(err[i],pw[(i*j)%n]))
        syn.append(s)
    return F,syn

if __name__=='__main__':
    F,syn=mk(1)
    _,m1,d1=bm_classic(syn,70,F)
    _,m2,d2=bm_invfree(syn,70,F)
    print(f'经典 BM：乘 {m1} 除 {d1} ⇒ T {m1*63+d1*405:,}')
    print(f'无逆 BM：乘 {m2} 除 {d2} ⇒ T {m2*63+d2*405:,}')
    print(f'差值：{(m2*63)-(m1*63+d1*405):+,} T')
