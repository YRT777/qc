"""dqi B 组（q864-q888）的活跃窗口重叠：从一次复位到下一次复位之间，有多少根同时在被用。

若最大重叠远小于 25，说明这 25 根可以压缩。
"""
import re, collections, heapq

QRE = re.compile(r'\bq(\d+)\b')
WRITE = {'X': [0], 'CX': [1], 'CCX': [2]}
BOTH = {'CSWAP': [1, 2], 'SWAP': [0, 1]}
GROUP = range(864, 889)

path = 'experiments/d14/dqi_v28.kmx'
ev = collections.defaultdict(list)     # wire -> [(op, 'R'|'W')]
n = 0
with open(path, encoding='utf-8') as f:
    for l in f:
        s = l.strip()
        if not s or s.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
            continue
        t = s.split(); op = t[0]
        q = [int(v) for v in QRE.findall(s)]
        if q:
            wset = WRITE.get(op) or []; both = BOTH.get(op) or []
            for j, w in enumerate(q):
                if w not in GROUP:
                    continue
                if op in ('R', 'HMR'):
                    ev[w].append((n, 'K'))          # 清零终点
                elif j in both or j in wset:
                    ev[w].append((n, 'W'))
                else:
                    ev[w].append((n, 'R'))
        n += 1

# 活跃窗口：从一次 K 之后的第一条事件，到下一次 K
ivals = []
for w, e in ev.items():
    ks = [i for i, (p, k) in enumerate(e) if k == 'K']
    bounds = [(-1, ks[0])] + [(a, b) for a, b in zip(ks, ks[1:])] + [(ks[-1], len(e))]
    for a, b in bounds:
        seg = e[a+1:b]
        if seg:
            ivals.append((seg[0][0], seg[-1][0], w))

pts = []
for s, t, w in ivals:
    pts.append((s, 1)); pts.append((t+1, -1))
pts.sort()
cur = mx = 0; at = 0
for p, d in pts:
    cur += d
    if cur > mx:
        mx = cur; at = p
print(f"B 组（25 根）活跃窗口数 = {len(ivals):,}")
print(f"最大同时活跃 = {mx}  （在 op {at:,}）")
live = sorted({w for s, t, w in ivals if s <= at <= t})
print(f"  该点活跃的 wire: {live}")
print(f"⇒ 若 {mx} < 25，理论上这 25 根可压到 {mx} 根 ⇒ Q 889 → {840 + mx}")
