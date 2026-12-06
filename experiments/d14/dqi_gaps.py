"""dqi：49 根 ancilla 的「写间隔」分布 —— 判断它们是草稿还是长期状态。

若写间隔中位数很小（< 几百 op），说明它们被反复复用（草稿），
那么把 AND 计算串行化就能用更少的 ancilla，而 Toffoli 数不变。
"""
import re, collections, statistics

QRE = re.compile(r'\bq(\d+)\b')
WRITE = {'X': [0], 'CX': [1], 'CCX': [2], 'R': [0], 'HMR': [0]}
BOTH = {'CSWAP': [1, 2], 'SWAP': [0, 1]}

path = 'experiments/d14/dqi_v28.kmx'
w = collections.defaultdict(list)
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
            for j, ww in enumerate(q):
                if (j in wset or j in both) and ww >= 840:
                    w[ww].append(n)
        n += 1

print(f"ops={n:,}  统计 ancilla 数={len(w)}")
rows = []
for ww, lst in w.items():
    gaps = [b - a for a, b in zip(lst, lst[1:])]
    if not gaps:
        continue
    rows.append((statistics.median(gaps), max(gaps), len(lst), ww))
rows.sort()
print(f"\n{'wire':>6}{'写次数':>10}{'间隔中位':>10}{'最大间隔':>10}")
for med, mx, cnt, ww in rows[:10]:
    print(f"  q{ww:<4}{cnt:>10,}{med:>10.0f}{mx:>10,}")
print("  ...")
for med, mx, cnt, ww in rows[-5:]:
    print(f"  q{ww:<4}{cnt:>10,}{med:>10.0f}{mx:>10,}")
allmed = [r[0] for r in rows]
print(f"\n全部 49 根的间隔中位数：min {min(allmed):.0f}  中位 {statistics.median(allmed):.0f}  max {max(allmed):.0f}")
print(f"间隔中位数 < 100 的 wire 数: {sum(1 for x in allmed if x < 100)}")
print(f"间隔中位数 < 1000 的 wire 数: {sum(1 for x in allmed if x < 1000)}")
