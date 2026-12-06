import importlib.util, random
spec=importlib.util.spec_from_file_location('o','experiments/tower_mul/onb12.py')
o=importlib.util.module_from_spec(spec)
import sys; sys.argv=['x']
try: spec.loader.exec_module(o)
except SystemExit: pass
import kickmix as km
F=km.GF2Field(12); M=o.M; A=o.A; lam=o.lam
def p2c(x):
    rows=[[(A[i]>>k)&1 for i in range(M)]+[(x>>k)&1] for k in range(M)]
    for c in range(M):
        p=next((r for r in range(c,M) if rows[r][c]),None)
        if p is None: return None
        rows[c],rows[p]=rows[p],rows[c]
        for r in range(M):
            if r!=c and rows[r][c]: rows[r]=[u^v for u,v in zip(rows[r],rows[c])]
    return [rows[i][M] for i in range(M)]
def c2p(c):
    r=0
    for i,b in enumerate(c):
        if b: r^=A[i]
    return r
rng=random.Random(3)
pairs=[(rng.randrange(1,4096), rng.randrange(1,4096)) for _ in range(10)]
for name,flip in (('λ',0),('λ转置',1)):
    for shift in (1,-1,0):
        ok=0
        for x,y in pairs:
            cx,cy=p2c(x),p2c(y)
            if cx is None or cy is None: continue
            cc=[0]*M
            for k in range(M):
                acc=0
                for (i,j) in lam:
                    ii,jj=(j,i) if flip else (i,j)
                    acc ^= cx[(ii+shift*k)%M] & cy[(jj+shift*k)%M]
                cc[k]=acc
            ok += (c2p(cc)==F.mul(x,y))
        print(f'{name:6s} shift={shift:+d}: {ok}/10')
