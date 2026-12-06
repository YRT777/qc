"""直接用高斯消元解 Toeplitz 系统，验 locator 是否正确。"""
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

def solve(F, A, b):
    """GF 上高斯消元，A 是 LxL，b 是 L。"""
    L=len(b); M=[row[:]+[b[i]] for i,row in enumerate(A)]
    for c in range(L):
        p=next((r for r in range(c,L) if M[r][c]!=0), None)
        if p is None: return None
        M[c],M[p]=M[p],M[c]
        inv=F.div(1, M[c][c])
        M[c]=[F.mul(v,inv) for v in M[c]]
        for r in range(L):
            if r!=c and M[r][c]!=0:
                f=M[r][c]
                M[r]=[F.add(M[r][k], F.mul(f, M[c][k])) for k in range(L+1)]
    return [M[i][L] for i in range(L)]

def roots_of(F, poly, n, pw):
    out=[]
    for i in range(n):
        x=pw[(-i)%n]; acc=0
        for c in reversed(poly): acc=F.add(F.mul(acc,x),c)
        if acc==0: out.append(i)
    return out

if __name__=='__main__':
    for w in (3,4,6):
        F, syn, pos, pw = setup(seed=1, w=w)
        # key equation: sum_{i=0..w} Lambda_i S_{r-i} = 0 for r = w..2w-1
        A=[[syn[r-i-1] for i in range(1, w+1)] for r in range(w, 2*w)]
        b=[syn[r] for r in range(w, 2*w)]
        sol=solve(F, A, b)
        if sol is None: print(f'重量 {w}: 系统奇异'); continue
        # Lambda_j = sol[j-1]; 注意 key eq 的符号：Lambda_j = sol (GF(2) 加法无符号)
        poly=[1]+sol
        r=roots_of(F, poly, 4095, pw)
        print(f'重量 {w}: 真实 {pos}')
        print(f'        解得根 {sorted(r)}  匹配 {sorted(r)==sorted(pos)}')
