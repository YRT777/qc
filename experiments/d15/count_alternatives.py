"""数三种求 key equation 的乘法/除法次数：古典 BM / Levinson（Toeplitz）/ 2x2 矩阵 BM。"""
import sys, random
sys.path.insert(0,'experiments/d15')
import kickmix as km

def make(seed=1, deg=12, n=4095, k=70, w=31):
    F=km.GF2Field(deg); rng=random.Random(seed)
    err=[0]*n
    pos=sorted(rng.sample(range(n), w))
    for p in pos: err[p]=rng.randrange(1,1<<deg)
    pw=[1]
    for _ in range(2*n): pw.append(F.mul(pw[-1],2))
    syn=[]
    for j in range(1,k+1):
        s=0
        for i in range(n):
            if err[i]: s=F.add(s,F.mul(err[i],pw[(i*j)%n]))
        syn.append(s)
    return F, syn, pos

def bm(F, syn, ns):
    mul=div=0; sigma=[1]; prev=[1]; L=0; m=1; b=1
    for r in range(ns):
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
    return sigma[:L+1], mul, div

def levinson(F, syn, L):
    """解 Toeplitz 系统求 locator：每步 2L 次乘法 + 1 次除法。"""
    mul=div=0
    a=[], 
    a=[1]; e=syn[0]
    for i in range(1, L+1):
        acc=syn[i]
        for j in range(1, i):
            acc=F.add(acc,F.mul(a[j], syn[i-j])); mul+=1
        k=F.div(acc, e); div+=1
        new=[1]
        for j in range(1, i):
            new.append(F.add(a[j], F.mul(k, a[i-j]))); mul+=1
        new.append(k)
        a=new
        e=F.add(e, F.mul(k, acc)); mul+=1
        if e==0: break
    return a, mul, div

def mat2x2(F, syn, ns):
    """2x2 矩阵形式：每轮乘一个 [[0,1],[gamma,delta]]，数其中的乘法。"""
    mul=0; div=0
    a,b,c,d = 1,0,0,1      # 累积矩阵
    deltas=[syn[0]]
    for r in range(1, ns):
        delta=syn[r]
        for j in range(1, min(r, len(deltas))+1):
            if j<=len(deltas): delta=F.add(delta, F.mul(deltas[j-1], syn[r-j])); mul+=1
        # 矩阵乘：4 次乘法，平分到每轮
        na = F.mul(c, delta); nb = F.add(d, F.mul(c, b) if False else 0)
        na = F.mul(c, delta); mul+=1
        nb = d; 
        nc = F.mul(a, delta); mul+=1
        nd = b
        a,b,c,d = na,nb,nc,nd
        deltas.append(delta)
    return deltas, mul, div

if __name__=='__main__':
    F, syn, pos = make(1)
    _, m1, d1 = bm(F, syn, 70)
    _, m2, d2 = levinson(F, syn, 35)
    _, m3, d3 = mat2x2(F, syn, 70)
    T = lambda m,d: m*63 + d*405
    print(f'古典 BM      乘 {m1:5d} 除 {d1:3d}  T {T(m1,d1):>9,}')
    print(f'Levinson     乘 {m2:5d} 除 {d2:3d}  T {T(m2,d2):>9,}')
    print(f'2x2 矩阵     乘 {m3:5d} 除 {d3:3d}  T {T(m3,d3):>9,}')
