"""验 Levinson 解出的 locator 根是否等于真实错误位置。"""
import sys, random
sys.path.insert(0,'experiments/d15')
import kickmix as km

def setup(seed=1, deg=12, n=4095, k=70, w=6):
    F=km.GF2Field(deg); rng=random.Random(seed)
    err=[0]*n; pos=sorted(rng.sample(range(n), w))
    for p in pos: err[p]=rng.randrange(1,1<<deg)
    pw=[1]
    for _ in range(2*n): pw.append(F.mul(pw[-1],2))
    syn=[sum([F.mul(err[i],pw[(i*j)%n]) for i in range(n) if err[i]],0) for j in range(1,k+1)]
    return F, syn, pos, pw

def levinson(F, syn, L):
    a=[1]; e=syn[0]
    for i in range(1, L+1):
        acc=syn[i]
        for j in range(1, i): acc=F.add(acc,F.mul(a[j], syn[i-j]))
        k=F.div(acc, e)
        new=[1]
        for j in range(1, i): new.append(F.add(a[j], F.mul(k, a[i-j])))
        new.append(k); a=new
        e=F.add(e, F.mul(k, acc))
        if e==0: return a, False
    return a, True

def roots_of(F, poly, n, pw):
    """Chien：找 poly(alpha^-i)=0 的 i。poly[0]=1 为首项。"""
    out=[]
    for i in range(n):
        x=pw[(-i)%n]
        acc=0
        for c in reversed(poly): acc=F.add(F.mul(acc,x),c)
        if acc==0: out.append(i)
    return out

if __name__=='__main__':
    for w in (3,6):
        F, syn, pos, pw = setup(seed=1, w=w)
        poly, ok = levinson(F, syn, w)
        r = roots_of(F, poly, 4095, pw)
        print(f'错误重量 {w}: 真实位置 {pos}')
        print(f'          Levinson 根 {r}   匹配 {sorted(r)==sorted(pos)}')
