"""实测反推正规基乘法的双线性表 μ：c_k = Σ μ_ij a_(i+k) b_(j+k)。"""
import kickmix as km
M=12
def pmul(a,b,mod=(1<<M)-1,m=M):
    r=0
    while b:
        if b&1: r^=a
        b>>=1; a<<=1
        if a>>m&1: a^=mod|(1<<m)
    return r&((1<<m)-1)
A=[]; cur=2
for i in range(M): A.append(cur); cur=pmul(cur,cur)
F=km.GF2Field(12)

def c2p(c):
    r=0
    for i,b in enumerate(c):
        if b: r^=A[i]
    return r

def p2c(x):
    rows=[[(A[i]>>k)&1 for i in range(M)]+[(x>>k)&1] for k in range(M)]
    for col in range(M):
        p=next((r for r in range(col,M) if rows[r][col]),None)
        if p is None: return None
        rows[col],rows[p]=rows[p],rows[col]
        for r in range(M):
            if r!=col and rows[r][col]: rows[r]=[u^v for u,v in zip(rows[r],rows[col])]
    return [rows[i][M] for i in range(M)]

# c0 的 μ_ij：a=e_i, b=e_j
mu={}
for i in range(M):
    for j in range(M):
        a=[0]*M; a[i]=1
        b=[0]*M; b[j]=1
        prod = F.mul(c2p(a), c2p(b))
        c = p2c(prod)
        if c is None: print('坐标解失败'); raise SystemExit
        if c[0]: mu[(i,j)]=1
print(f'c0 的非零项 {len(mu)}')
print(sorted(mu))

# 用 μ 重建乘法并验
def product_from_mu(a, b):
    c=[0]*M
    for k in range(M):
        acc=0
        for (i,j) in mu:
            acc ^= a[(i+k)%M] & b[(j+k)%M]
        c[k]=acc
    return c

import random
rng=random.Random(11); ok=0
for _ in range(20):
    x=rng.randrange(1,4096); y=rng.randrange(1,4096)
    cx,cy=p2c(x),p2c(y)
    if cx is None or cy is None: continue
    got=c2p(product_from_mu(cx,cy))
    ok += (got==F.mul(x,y))
print(f'35 项表重建乘法：{ok}/20 正确')

# 诊断：分别反推 c_0 与 c_1 的表，看差多少
def mu_for(k):
    out={}
    for i in range(M):
        for j in range(M):
            a=[0]*M; a[i]=1; b=[0]*M; b[j]=1
            c=p2c(F.mul(c2p(a),c2p(b)))
            if c and c[k]: out[(i,j)]=1
    return out
m0, m1 = mu_for(0), mu_for(1)
print(f'c0 项数 {len(m0)}, c1 项数 {len(m1)}')
shifted={( (i+1)%M, (j+1)%M) for (i,j) in m0}
print(f'c0 平移一格后与 c1 相同: {shifted==set(m1)}')
print(f'交集 {len(set(m0)&set(m1))}, 并集 {len(set(m0)|set(m1))}')

shifted2={((i-1)%M,(j-1)%M) for (i,j) in m0}
print(f'c0 反向平移一格 == c1: {shifted2==set(m1)}')
def product_mu_dir(a,b,d):
    c=[0]*M
    for k in range(M):
        acc=0
        for (i,j) in m0:
            acc ^= a[(i+d*k)%M] & b[(j+d*k)%M]
        c[k]=acc
    return c
for d in (+1,-1):
    ok=0
    for _ in range(20):
        x=rng.randrange(1,4096); y=rng.randrange(1,4096)
        cx,cy=p2c(x),p2c(y)
        if cx is None: continue
        ok += (c2p(product_mu_dir(cx,cy,d))==F.mul(x,y))
    print(f'方向 {d:+d}: {ok}/20')

cnt=[len(mu_for(k)) for k in range(M)]
print('各 c_k 的项数:', cnt)
print('最小', min(cnt), '最大', max(cnt))

allpairs=set()
for k in range(M):
    allpairs |= set(mu_for(k))
print(f'12 个坐标合起来的不同的 (i,j) 乘积数: {len(allpairs)}')
