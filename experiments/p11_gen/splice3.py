"""拼接搜索 v3：状态 **+ 累积相位** 都相同才算可拼接（v2 只比状态，必然假阳）。"""
import numpy as np, itertools, hashlib, os
from fractions import Fraction
import kickmix as km

N = 3133452
rng = np.random.default_rng(999)
XS = np.unique(np.r_[np.array([1,2,3,161], dtype=np.int64), rng.integers(1, N+1, 20000)]).astype(np.int64)
K = len(XS); print(f"样本 {K}", flush=True)

CANDS = {
 'gengsr': '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v22/invsqrt.kmb',
 'a15b':   '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov11a/invsqrt.kmb',
 'c6a':    '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_busyaprime_33-qcc-v8-members/invsqrt.kmb',
}
TOF = ('CCX','CCZ','CSWAP')
U = np.uint64(1 << 63)
U2 = np.uint64(1 << 62)
U3 = np.uint64(1 << 61)

def ang_units(s):
    f = Fraction(s)
    return np.uint64(int(f * (1 << 64)) & ((1 << 64) - 1))

def load_kmx(path, tag):
    tmp = f'sp_{tag}.kmx'
    if not os.path.exists(tmp):
        km.Circuit.from_file(path).to_file(tmp, format='kmx')
    raw = open(tmp, encoding='utf-8').read().split('\n')
    head = [l for l in raw if l.startswith(('REGISTER','APPEND_TO_REGISTER'))]
    ops = [l.strip() for l in raw if l.strip() and not l.startswith(('REGISTER','APPEND_TO_REGISTER'))]
    return head, ops

def run(ops, Q):
    st = [np.zeros(K, dtype=bool) for _ in range(Q)]
    for j in range(22): st[j] = ((XS >> j) & 1).astype(bool)
    ph = np.zeros(K, dtype=np.uint64)
    pref = [0]*(len(ops)+1); suf = [0]*(len(ops)+1)
    tofs = [1 if l.split()[0] in TOF else 0 for l in ops]
    for i in range(len(ops)-1, -1, -1): suf[i] = suf[i+1] + tofs[i]
    snaps = {}; c = 0
    for i, l in enumerate(ops):
        t = l.split(); op = t[0]
        q = [int(x[1:]) for x in t[1:] if x.startswith('q')]
        if op == 'X': st[q[0]] = ~st[q[0]]
        elif op == 'CX': st[q[1]] = st[q[1]] ^ st[q[0]]
        elif op == 'CCX': st[q[2]] = st[q[2]] ^ (st[q[0]] & st[q[1]])
        elif op == 'CSWAP':
            d = st[q[0]] & (st[q[1]] ^ st[q[2]]); st[q[1]] ^= d; st[q[2]] ^= d
        elif op == 'SWAP': st[q[0]], st[q[1]] = st[q[1]], st[q[0]]
        elif op == 'HMR': st[q[0]] = np.zeros(K, dtype=bool)
        elif op == 'Z_POW':
            u = ang_units(t[-1]); ph = ph + u*np.uint64(st[q[0]].astype(np.uint64))
        elif op == 'Z': ph = ph + U*np.uint64(st[q[0]].astype(np.uint64))
        elif op == 'S': ph = ph + U2*np.uint64(st[q[0]].astype(np.uint64))
        elif op == 'T': ph = ph + U3*np.uint64(st[q[0]].astype(np.uint64))
        elif op == 'CZ': ph = ph + U*np.uint64((st[q[0]] & st[q[1]]).astype(np.uint64))
        elif op == 'CCZ': ph = ph + U*np.uint64((st[q[0]] & st[q[1]] & st[q[2]]).astype(np.uint64))
        if op in TOF: c += 1
        pref[i+1] = c
        h = hashlib.blake2b(np.packbits(np.array(st, dtype=np.uint8), axis=1).tobytes()
                            + ph.tobytes(), digest_size=16).digest()
        snaps.setdefault(h, []).append(i+1)
    return dict(Q=Q, ops=ops, snaps=snaps, pref=pref, suf=suf)

D = {}
for tag, p in CANDS.items():
    Q = km.Circuit.from_file(p).num_qubits
    head, ops = load_kmx(p, tag)
    D[tag] = dict(run(ops, Q), head=head)
    print(f"{tag}: ops={len(ops)} T={D[tag]['suf'][0]} 不同(态+相位)={len(D[tag]['snaps'])}", flush=True)

print("\n=== 逐对（状态+相位 同时相同）===", flush=True)
best = []
for a, b in itertools.permutations(CANDS, 2):
    A, B = D[a], D[b]
    common = set(A['snaps']) & set(B['snaps'])
    print(f"  {a} ∩ {b}: {len(common)} 个共同态", flush=True)
    loc = None
    for k in common:
        for i in A['snaps'][k]:
            pi = A['pref'][i]
            for j in B['snaps'][k]:
                tot = pi + B['suf'][j]
                if loc is None or tot < loc[0]: loc = (tot, i, j)
    if loc:
        print(f"     最优 {a}[0:{loc[1]}] + {b}[{loc[2]}:] ⇒ T={loc[0]}", flush=True)
        best.append((loc[0], a, loc[1], b, loc[2]))
best.sort()
print("\n=== 候选 ===")
for t,a,i,b,j in best[:6]: print(f"  T={t}: {a}[0:{i}] + {b}[{j}:]")
for rank,(t,a,i,b,j) in enumerate(best[:6]):
    lines = D[a]['head'] + D[a]['ops'][:i] + D[b]['ops'][j:]
    open(f'sp3_{rank}_{t}.kmx','w',encoding='utf-8').write('\n'.join(lines)+'\n')
print(f"已写 {min(6,len(best))} 个")
