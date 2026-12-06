"""拼接搜索：找两个 invsqrt 电路的「共同中间态」，从而 A[0:i] + B[j:] 也是正确电路。

判据：在 512 个随机 x 上，两个电路在 (i, j) 处的 62 个 wire 值完全相同（样本级），
再用全量 verifier 确认。
"""
import numpy as np, re, itertools, random
import kickmix as km

N = 3133452
rng = np.random.default_rng(7)
XS = np.unique(np.r_[np.array([1,2,3,161,1000,65536], dtype=np.int64),
                     rng.integers(1, N+1, 512)]).astype(np.int64)
K = len(XS)
print(f"样本 {K} 个 x")

def load_ops(path):
    tmp = path.replace('/', '_').replace('.kmb','') + '.kmx'
    c = km.Circuit.from_file(path)
    c.to_file(tmp, format='kmx')
    Q = c.num_qubits
    ops = []
    for l in open(tmp, encoding='utf-8'):
        l = l.strip()
        if not l or l.startswith(('REGISTER','APPEND_TO_REGISTER','INFO_TAG')):
            continue
        t = l.split()
        q = [int(x[1:]) for x in t[1:] if x.startswith('q')]
        ops.append((t[0], q))
    return Q, ops

def init_state(Q):
    # wire j 的值（对样本 x），返回 list of np.bool_ arrays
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
    elif op == 'SWAP':
        st[q[0]], st[q[1]] = st[q[1]], st[q[0]]
    elif op == 'HMR':
        st[q[0]] = np.zeros(K, dtype=bool)
    # Z / CZ / CCZ / Z_POW / S / T / NEG / BIT_* 不影响计算基值

def key_of(st):
    return bytes(np.packbits(np.array(st, dtype=np.uint8), axis=1).tobytes())

MAXOP = 2500
def snapshots(path):
    Q, ops = load_ops(path)
    st = init_state(Q)
    snaps = {}
    for i, (op, q) in enumerate(ops[:MAXOP]):
        apply_op(op, q, st)
        if i % 1 == 0:
            snaps.setdefault(key_of(st), []).append(i + 1)   # 状态 = 执行完 op i 之后
    return Q, ops, snaps

CANDS = {
 'gengsr1392': '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v22/invsqrt.kmb',
 'a15b1381':   '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov11a/invsqrt.kmb',
 'c6a1380':    '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_busyaprime_33-qcc-v8-members/invsqrt.kmb',
}
data = {}
for name, p in CANDS.items():
    Q, ops, snaps = snapshots(p)
    data[name] = (Q, ops, snaps)
    print(f"{name}: Q={Q} ops={len(ops)} 快照(不同态)={len(snaps)} 前{MAXOP} op", flush=True)

print("\n=== 找共同中间态（跨电路）===")
names = list(CANDS)
found = []
for a, b in itertools.permutations(names, 2):
    A, B = data[a][2], data[b][2]
    common = set(A) & set(B)
    if not common: continue
    print(f"  {a} ∩ {b}: {len(common)} 个共同态")
    for k in list(common)[:6]:
        ia = A[k][:3]; ib = B[k][:3]
        print(f"     A 在第 {ia} op 后 == B 在第 {ib} op 后")
        found.append((a, ia[0], b, ib[0]))
if not found:
    print("  ❌ 前 2500 op 内没有共同态")
