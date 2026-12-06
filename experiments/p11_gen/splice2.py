"""拼接搜索 v2：20000 采样 + blake2b 状态哈希（假匹配率大幅下降），全长度扫描。"""
import numpy as np, itertools, hashlib, subprocess, os
import kickmix as km

N = 3133452
rng = np.random.default_rng(12345)
XS = np.unique(rng.integers(1, N+1, 20000)).astype(np.int64)
XS = np.unique(np.r_[np.array([1,2,3,161], dtype=np.int64), XS]).astype(np.int64)
K = len(XS); print(f"样本 {K}", flush=True)

CANDS = {
 'gengsr': '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v22/invsqrt.kmb',
 'a15b':   '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov11a/invsqrt.kmb',
 'c6a':    '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_busyaprime_33-qcc-v8-members/invsqrt.kmb',
}
TOF = ('CCX','CCZ','CSWAP')

def load_kmx(path, tag):
    tmp = f'sp_{tag}.kmx'
    if not os.path.exists(tmp):
        km.Circuit.from_file(path).to_file(tmp, format='kmx')
    raw = open(tmp, encoding='utf-8').read().split('\n')
    head = [l for l in raw if l.startswith(('REGISTER','APPEND_TO_REGISTER'))]
    ops = [l.strip() for l in raw if l.strip() and not l.startswith(('REGISTER','APPEND_TO_REGISTER'))]
    return head, ops

def init_state(Q):
    st = [np.zeros(K, dtype=bool) for _ in range(Q)]
    for j in range(22): st[j] = ((XS >> j) & 1).astype(bool)
    return st

def apply(op, q, st):
    if op == 'X': st[q[0]] = ~st[q[0]]
    elif op == 'CX': st[q[1]] = st[q[1]] ^ st[q[0]]
    elif op == 'CCX': st[q[2]] = st[q[2]] ^ (st[q[0]] & st[q[1]])
    elif op == 'CSWAP':
        d = st[q[0]] & (st[q[1]] ^ st[q[2]]); st[q[1]] ^= d; st[q[2]] ^= d
    elif op == 'SWAP': st[q[0]], st[q[1]] = st[q[1]], st[q[0]]
    elif op == 'HMR': st[q[0]] = np.zeros(K, dtype=bool)

D = {}
for tag, p in CANDS.items():
    Q = km.Circuit.from_file(p).num_qubits
    head, ops = load_kmx(p, tag)
    st = init_state(Q)
    pref = [0]*(len(ops)+1); c = 0
    suf = [0]*(len(ops)+1)
    tofs = [1 if l.split()[0] in TOF else 0 for l in ops]
    for i in range(len(ops)-1, -1, -1): suf[i] = suf[i+1] + tofs[i]
    snaps = {}
    for i, l in enumerate(ops):
        t = l.split(); q = [int(x[1:]) for x in t[1:] if x.startswith('q')]
        apply(t[0], q, st)
        if t[0] in TOF: c += 1
        pref[i+1] = c
        h = hashlib.blake2b(np.packbits(np.array(st, dtype=np.uint8), axis=1).tobytes(), digest_size=16).digest()
        snaps.setdefault(h, []).append(i+1)
    D[tag] = dict(Q=Q, head=head, ops=ops, snaps=snaps, pref=pref, suf=suf)
    print(f"{tag}: ops={len(ops)} T={suf[0]} 不同态={len(snaps)}", flush=True)

print("\n=== 逐对（全长度）===", flush=True)
best = []
for a, b in itertools.permutations(CANDS, 2):
    A, B = D[a], D[b]
    common = set(A['snaps']) & set(B['snaps'])
    loc = None
    for k in common:
        for i in A['snaps'][k]:
            pi = A['pref'][i]
            for j in B['snaps'][k]:
                tot = pi + B['suf'][j]
                if loc is None or tot < loc[0]: loc = (tot, i, j)
    if loc:
        print(f"  {a}[0:{loc[1]}] + {b}[{loc[2]}:] ⇒ T={loc[0]}", flush=True)
        best.append((loc[0], a, loc[1], b, loc[2]))
best.sort()
print("\n=== 全部候选（按 T 排序）===")
for t,a,i,b,j in best[:8]: print(f"  T={t}: {a}[0:{i}] + {b}[{j}:]")
for rank,(t,a,i,b,j) in enumerate(best[:8]):
    A, B = D[a], D[b]
    lines = A['head'] + A['ops'][:i] + B['ops'][j:]
    open(f'sp2_{rank}_{t}.kmx','w',encoding='utf-8').write('\n'.join(lines)+'\n')
print(f"\n已写 {min(8,len(best))} 个候选")
