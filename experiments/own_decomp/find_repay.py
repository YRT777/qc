"""找 v(x) 在后面哪个时刻等于某根线，或是两根线的与。"""
import sys, itertools
import numpy as np
sys.path.insert(0,'experiments/own_decomp')
from wires import state_at
xs=np.random.default_rng(2).integers(1,3133453,2000)
v=state_at(20657, xs)[34]
print('v 为 1 的比例', v.mean())
best=[]
for t in (20960, 21000, 22000, 24000, 28000, 32000, 35000):
    W=state_at(t, xs)
    for q in range(36):
        if np.array_equal(W[q], v): best.append((t,'单线',q,None)); 
    # 两线之与
    for a,b in itertools.combinations(range(36),2):
        if np.array_equal(W[a]&W[b], v): best.append((t,'与',a,b))
    print(f'  t={t} 已查，累计命中 {len(best)}')
print('\n命中:')
for x in best[:10]: print('  ', x)
