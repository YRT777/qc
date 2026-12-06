"""dqi 电路的 wire 画像：每根 wire 的引用次数、角色（syndrome / ancilla）。"""
import re, collections, sys

QRE = re.compile(r'\bq(\d+)\b')
WRITE = {'X': [0], 'CX': [1], 'CCX': [2], 'R': [0], 'HMR': [0]}
BOTH = {'CSWAP': [1, 2], 'SWAP': [0, 1]}

path = sys.argv[1] if len(sys.argv) > 1 else 'experiments/d14/dqi_v28.kmx'
cnt = collections.Counter()
as_target = collections.Counter()
first = {}
last = {}
n = 0
with open(path, encoding='utf-8') as f:
    for l in f:
        s = l.strip()
        if not s or s.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
            continue
        t = s.split()
        op = t[0]
        q = [int(v) for v in QRE.findall(s)]
        if not q:
            n += 1
            continue
        wset = WRITE.get(op) or []
        both = BOTH.get(op) or []
        for k, w in enumerate(q):
            cnt[w] += 1
            first.setdefault(w, n)
            last[w] = n
            if k in both or k in wset:
                as_target[w] += 1
        n += 1

Q = 889
print(f"ops={n:,}  wire 总数={len(cnt)}")
rows = sorted(cnt.items(), key=lambda x: x[1])
print("\n引用次数最少的 25 根（可能是 ancilla）：")
print(f"{'wire':>6}{'引用':>8}{'被写':>8}{'首':>10}{'末':>10}")
for w, c in rows[:25]:
    print(f"  q{w:<4}{c:>8}{as_target[w]:>8}{first[w]:>10}{last[w]:>10}")
import statistics
vals = list(cnt.values())
print(f"\n引用次数：中位 {statistics.median(vals):.0f}  最小 {min(vals)}  最大 {max(vals)}")
print(f"引用 < 1000 的 wire 数: {sum(1 for v in vals if v < 1000)}")
print(f"引用 < 10000 的 wire 数: {sum(1 for v in vals if v < 10000)}")
