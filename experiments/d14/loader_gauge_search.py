"""chem loader 的 gauge 搜索：在等价的 gauge 里找让 AND 数更小的那个。

目标函数：Σ over 15 个 loader 的 `plan()['transformed_paired_products']`
          （编译器那套构造的 AND 数代理；maoxin 的构造不同，但方向应该一致）

自由度：树上每个节点整体翻符号 ⇒ 相连边角度 +128（旋转等价，词表变）
约束：gauge 后必须通过 `require_redundant_sign_bit`，且 decode 等价
"""
import sys, time, collections
import numpy as np

C = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov10c/sources/dfthcsos_8p5558_complete_with_compiler/dfthcsos_verified_8p555840/compiler'
sys.path.insert(0, C)
import rank_parity as RP

BROT, LOWBITS, BATCH = 8, 2, 5
z = np.load('/Users/yurentao/Documents/分析/kaggle/QC/submissions/v29/dfthcsos/submission.npz',
            allow_pickle=True)
W = z['angle_words'].astype(np.int64)
E = z['tree_edges']
NW, NE = W.shape
MOD = 1 << BROT

adj = collections.defaultdict(list)
for k, (p, q) in enumerate(E):
    adj[int(p)].append(k)
    adj[int(q)].append(k)
nodes = sorted(adj)
print(f'words {W.shape}  边 {NE}  节点 {len(nodes)}')


def apply_gauge(flips):
    """flips: 节点集合（这些节点翻符号 ⇒ 相连边 +128）"""
    W2 = W.copy()
    for v in flips:
        for k in adj[v]:
            W2[:, k] = (W2[:, k] + MOD // 2) % MOD
    return W2


def cost(words_canon):
    """15 个 loader 的 AND 数代理之和"""
    tot = 0
    detail = []
    for k in range(0, NE, BATCH):
        lo, hi = k, min(k + BATCH, NE)
        cur = words_canon[:, lo:hi]
        if lo > 0:
            prev = words_canon[:, lo - BATCH:lo]
            d = cur ^ prev
        else:
            d = cur.copy()
        try:
            ac, terms, rep = RP.plan(d, BROT, LOWBITS)
            v = rep['transformed_paired_products']
        except Exception as e:
            return None, str(e)[:60]
        tot += v
        detail.append(v)
    return tot, detail


# 基准
w0, _ = RP.canonical_gauge(W, E, BROT)
base, det = cost(w0)
print(f'\n基准（canonical）：总 AND 代理 = {base}  明细 {det}')

# 局部搜索：逐个尝试翻节点
t0 = time.time()
cur_flips = set()
cur_cost = base
improved = True
rounds = 0
while improved and rounds < 3:
    improved = False
    rounds += 1
    for v in nodes:
        trial = set(cur_flips) ^ {v}
        w2, _ = RP.canonical_gauge(apply_gauge(trial), E, BROT)
        c, _ = cost(w2)
        if c is not None and c < cur_cost:
            cur_cost, cur_flips = c, trial
            improved = True
            print(f'  第 {rounds} 轮 翻节点 {v}: {base} → {cur_cost}（{(cur_cost/base-1)*100:+.1f}%）')
    print(f'  第 {rounds} 轮结束：{cur_cost}  已翻 {len(cur_flips)} 个节点  用时 {time.time()-t0:.0f}s')

print(f'\n最终：{cur_cost}（基准 {base}，{(cur_cost/base-1)*100:+.1f}%）')
if cur_flips:
    print(f'翻过的节点：{sorted(cur_flips)}')
    np.save('/tmp/gauge_flips.npy', np.array(sorted(cur_flips)))
