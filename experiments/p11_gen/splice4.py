"""拼接搜索 v4：用验证过的 symexec（含经典比特 + 相位）做等价判据。"""
import sys, itertools, os
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src')
import numpy as np
from symexec import SymExec, load_kmx_ops
import kickmix as km

CANDS = {
 'gengsr': '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v22/invsqrt.kmb',
 'a15b':   '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov11a/invsqrt.kmb',
 'c6a':    '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v26/invsqrt.kmb',
}
TOF = ('CCX','CCZ','CSWAP')

rng = np.random.default_rng(777)
XS = np.unique(np.r_[[1,2,3,161], rng.integers(1, 3133453, 700)]).astype(np.int64)
K = len(XS)

D = {}
for tag, p in CANDS.items():
    kmx = f'/tmp/sp4_{tag}.kmx'
    c = km.Circuit.from_file(p); c.to_file(kmx, format='kmx')
    head, ops = load_kmx_ops(kmx)
    tofs = [1 if l.split()[0] in TOF else 0 for l in ops]
    suf = [0]*(len(ops)+1)
    for i in range(len(ops)-1, -1, -1): suf[i] = suf[i+1] + tofs[i]
    ex = SymExec(c.num_qubits, XS)
    snaps = {}
    for i, l in enumerate(ops):
        ex.step(l)
        snaps.setdefault(ex.snapshot_key(), []).append(i+1)
    pref = [0]*(len(ops)+1)
    # 前缀 Toffoli 直接数
    c0 = 0
    for i, l in enumerate(ops):
        if tofs[i]: c0 += 1
        pref[i+1] = c0
    D[tag] = dict(head=head, ops=ops, snaps=snaps, pref=pref, suf=suf, T=suf[0])
    print(f"{tag}: ops={len(ops)} T={suf[0]} 不同(态+相位+经典)={len(snaps)}", flush=True)

print("\n=== 共同点 ===")
best=[]
for a, b in itertools.permutations(CANDS, 2):
    A, B = D[a], D[b]
    common = set(A['snaps']) & set(B['snaps'])
    print(f"  {a} ∩ {b}: {len(common)}", flush=True)
    loc=None
    for k in common:
        for i in A['snaps'][k]:
            pi=A['pref'][i]
            for j in B['snaps'][k]:
                tot=pi+B['suf'][j]
                if loc is None or tot<loc[0]: loc=(tot,i,j)
    if loc:
        print(f"     最优 {a}[0:{loc[1]}] + {b}[{loc[2]}:] ⇒ T={loc[0]}", flush=True)
        best.append((loc[0],a,loc[1],b,loc[2]))
best.sort()
print("\n=== 候选 ===")
for t,a,i,b,j in best[:6]: print(f"  T={t}: {a}[0:{i}] + {b}[{j}:]")
for r,(t,a,i,b,j) in enumerate(best[:6]):
    lines = D[a]['head'] + D[a]['ops'][:i] + D[b]['ops'][j:]
    open(f'/tmp/sp4_{r}_{t}.kmx','w',encoding='utf-8').write('\n'.join(lines)+'\n')
print("已写候选到 /tmp/sp4_*.kmx")
