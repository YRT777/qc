"""在共同中间态里，找「A前缀 + B后缀」Toffoli 最少的拼接点，生成 kmx 并验证。"""
import numpy as np, itertools, os, subprocess
import kickmix as km

N = 3133452
rng = np.random.default_rng(7)
XS = np.unique(np.r_[np.array([1,2,3,161,1000,65536], dtype=np.int64),
                     rng.integers(1, N+1, 400)]).astype(np.int64)
K = len(XS)

CANDS = {
 'gengsr': '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v22/invsqrt.kmb',
 'a15b':   '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov11a/invsqrt.kmb',
 'c6a':    '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_busyaprime_33-qcc-v8-members/invsqrt.kmb',
}
TOF = ('CCX','CCZ','CSWAP')

def load_kmx(path, tag):
    tmp = f'sp_{tag}.kmx'
    km.Circuit.from_file(path).to_file(tmp, format='kmx')
    raw = open(tmp, encoding='utf-8').read().split('\n')
    head = [l for l in raw if l.startswith(('REGISTER','APPEND_TO_REGISTER'))]
    ops = [(i, l.strip()) for i, l in enumerate(raw)
           if l.strip() and not l.startswith(('REGISTER','APPEND_TO_REGISTER'))]
    return head, ops

def init_state(Q):
    st = [np.zeros(K, dtype=bool) for _ in range(Q)]
    for j in range(22):
        st[j] = ((XS >> j) & 1).astype(bool)
    return st

def apply_op(op, q, st):
    if op == 'X': st[q[0]] = ~st[q[0]]
    elif op == 'CX': st[q[1]] = st[q[1]] ^ st[q[0]]
    elif op == 'CCX': st[q[2]] = st[q[2]] ^ (st[q[0]] & st[q[1]])
    elif op == 'CSWAP':
        d = st[q[0]] & (st[q[1]] ^ st[q[2]])
        st[q[1]] = st[q[1]] ^ d; st[q[2]] = st[q[2]] ^ d
    elif op == 'SWAP': st[q[0]], st[q[1]] = st[q[1]], st[q[0]]
    elif op == 'HMR': st[q[0]] = np.zeros(K, dtype=bool)

def key_of(st):
    return bytes(np.packbits(np.array(st, dtype=np.uint8), axis=1).tobytes())

MAXOP = 2600
D = {}
for tag, p in CANDS.items():
    Q = km.Circuit.from_file(p).num_qubits
    head, ops = load_kmx(p, tag)
    st = init_state(Q)
    snaps = {}
    pref = [0] * (min(MAXOP, len(ops)) + 1)
    c = 0
    for i, (gi, l) in enumerate(ops[:MAXOP]):
        t = l.split(); q = [int(x[1:]) for x in t[1:] if x.startswith('q')]
        apply_op(t[0], q, st)
        if t[0] in TOF: c += 1
        pref[i+1] = c
        snaps.setdefault(key_of(st), []).append(i+1)
    # 后缀 toffoli 数（从 op j 到末尾）
    tofs = [1 if l.split()[0] in TOF else 0 for _, l in ops]
    suf = [0]*(len(ops)+1)
    for i in range(len(ops)-1, -1, -1):
        suf[i] = suf[i+1] + tofs[i]
    D[tag] = dict(Q=Q, head=head, ops=ops, snaps=snaps, pref=pref, suf=suf)
    print(f"{tag}: ops={len(ops)} totalT={suf[0]}", flush=True)

print("\n=== 逐对找最优拼接 ===")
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
                if loc is None or tot < loc[0]:
                    loc = (tot, i, j)
    if loc is None: continue
    print(f"  {a}[0:{loc[1]}] + {b}[{loc[2]}:] ⇒ T={loc[0]}（{a}={A['suf'][0]}, {b}={B['suf'][0]}）")
    best.append((loc[0], a, loc[1], b, loc[2]))
best.sort()
print("\n=== 前三 ===")
for t,a,i,b,j in best[:3]:
    print(f"  T={t}: {a}[0:{i}] + {b}[{j}:]")

# 生成前 3 个
for rank,(t,a,i,b,j) in enumerate(best[:3]):
    A, B = D[a], D[b]
    lines = A['head'] + [l for _, l in A['ops'][:i]] + [l for _, l in B['ops'][j:]]
    out = f'splice_{rank}_{t}.kmx'
    open(out,'w',encoding='utf-8').write('\n'.join(lines) + '\n')
    print(f"  已写 {out}（{len(lines)} 行）")
