"""dqi：分段画像 —— 低索引（疑似 syndrome）vs 高索引（疑似 ancilla）。"""
import re, collections, sys

QRE = re.compile(r'\bq(\d+)\b')
WRITE = {'X': [0], 'CX': [1], 'CCX': [2], 'R': [0], 'HMR': [0]}
BOTH = {'CSWAP': [1, 2], 'SWAP': [0, 1]}

path = 'experiments/d14/dqi_v28.kmx'
cnt = collections.Counter()
as_t = collections.Counter()
first, last = {}, {}
n = 0
with open(path, encoding='utf-8') as f:
    for l in f:
        s = l.strip()
        if not s or s.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
            continue
        t = s.split(); op = t[0]
        q = [int(v) for v in QRE.findall(s)]
        if not q:
            n += 1; continue
        wset = WRITE.get(op) or []; both = BOTH.get(op) or []
        for k, w in enumerate(q):
            cnt[w] += 1
            first.setdefault(w, n); last[w] = n
            if k in both or k in wset:
                as_t[w] += 1
        n += 1

print(f"ops={n:,}")
for lo, hi, name in [(0, 840, '低段 0–839'), (840, 889, '高段 840–888')]:
    ws = [w for w in range(lo, hi) if w in cnt]
    if not ws:
        continue
    c = [cnt[w] for w in ws]
    t_ = [as_t[w] for w in ws]
    print(f"\n{name}: {len(ws)} 根")
    print(f"  引用次数: 中位 {sorted(c)[len(c)//2]:,}  最小 {min(c):,}  最大 {max(c):,}")
    print(f"  被写次数: 中位 {sorted(t_)[len(t_)//2]:,}  最小 {min(t_):,}  最大 {max(t_):,}")
    print(f"  首次引用: 最小 {min(first[w] for w in ws):,}  最大 {max(first[w] for w in ws):,}")
    print(f"  末次引用: 最小 {min(last[w] for w in ws):,}  最大 {max(last[w] for w in ws):,}")

print("\n高段每根的明细（前 20）：")
for w in range(840, 889):
    if w in cnt:
        print(f"  q{w}: 引用 {cnt[w]:>9,}  被写 {as_t[w]:>8,}  首 {first[w]:>10,}  末 {last[w]:>10,}")
