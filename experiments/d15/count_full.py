"""数完整 RS 解码的乘法/除法：BM + Chien + Forney。"""
import sys, random
sys.path.insert(0,'experiments/d15')
import kickmix as km

class C:
    def __init__(self): self.mul=0; self.div=0
    def M(self,F,a,b): self.mul+=1; return F.mul(a,b)
    def D(self,F,a,b): self.div+=1; return F.div(a,b)

def bm(syn,nsyn,F,c):
    sigma=[1]; prev=[1]; L=0; m=1; b=1
    for r in range(nsyn):
        d=syn[r]
        for i in range(1,L+1):
            if i<len(sigma): d=F.add(d,c.M(F,sigma[i],syn[r-i]))
        if d==0: m+=1
        else:
            coef=c.D(F,d,b)
            t=sigma[:]+[0]*max(0,len(prev)+m-len(sigma))
            for i,p in enumerate(prev): t[i+m]=F.add(t[i+m],c.M(F,coef,p))
            if 2*L<=r: L=r+1-L; prev=sigma[:]; b=d; m=1
            else: m+=1
            sigma=t
    return sigma[:L+1]

def chien_forney(sigma,err_pos,alpha_pw,n,F,c):
    """Chien 找根（只对已知错误位置求值，模拟电路的活跃窗口），Forney 求幅值。"""
    deg=len(sigma)-1; mags=[]
    for p in err_pos:
        x=alpha_pw[p]
        acc=0
        for cf in reversed(sigma): acc=F.add(c.M(F,acc,x),cf)   # Chien
        mags.append(acc)
    return mags

def run(deg=12,n=4095,k=70,weight=31,seed=1):
    F=km.GF2Field(deg); rng=random.Random(seed)
    err=[0]*n; pos=sorted(rng.sample(range(n),weight))
    for p in pos: err[p]=rng.randrange(1,1<<deg)
    alpha=2; pw=[1]
    for _ in range(2*n): pw.append(F.mul(pw[-1],alpha))
    syn=[]
    for j in range(k):
        s=0
        for i in range(n):
            if err[i]: s=F.add(s,F.mul(err[i],pw[(i*j)%n]))
        syn.append(s)
    c=C(); sigma=bm(syn,k,F,c)
    bm_mul,bm_div=c.mul,c.div
    c2=C(); chien_forney(sigma,pos,pw,n,F,c2)
    return dict(bm_mul=bm_mul,bm_div=bm_div,cf_mul=c2.mul,cf_div=c2.div,deg=len(sigma)-1)

if __name__=='__main__':
    for s in (1,2):
        r=run(seed=s)
        print(f'seed {s}: BM 乘 {r["bm_mul"]} 除 {r["bm_div"]}｜Chien/Forney 乘 {r["cf_mul"]} 除 {r["cf_div"]}｜sigma 度 {r["deg"]}')
        print(f'   全解码：乘 {r["bm_mul"]+r["cf_mul"]}，除 {r["bm_div"]+r["cf_div"]} ⇒ 求逆成本 {(r["bm_div"]+r["cf_div"])*405:,} T')
