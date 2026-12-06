"""dqi：每根 wire 的「最后被读」位置 —— 判断 syndrome 有没有中途闲置的空间。

若某根 syndrome 线在峰值之前就再也不会被读，它就可以被回收给 ancilla 用。
"""
import re, collections
import numpy as np

QRE = re.compile(r'\bq(\d+)\b')
path = '/Users/yurentao/Documents/分析/kaggle/QC/experiments/d14/dqi_v28.kmx'

last_read = {}
first = {}
live_after = []          # 每 1M op 采样一次：还有多少根 wire 的 last_read 在此之后
n = 0
with open(path, encoding='utf-8') as f:
    for l in f:
        s = l.strip()
        if not s or s.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
            continue
        q = [int(v) for v in QRE.findall(s)]
        for w in q:
            last_read[w] = n
            first.setdefault(w, n)
        if n % 2_000_000 == 0:
            live_after.append((n, None))
        n += 1

print(f'ops={n:,}  wire 数={len(last_read)}')
lr = np.array([last_read.get(w, -1) for w in range(889)])

# 在若干关键时刻，统计「syndrome（<840）」还有多少根以后要被读
print(f"\n{'时刻':>12}{'syndrome 还要用':>16}{'ancilla 还要用':>15}{'总活跃':>9}")
for t in [0, 11_000_000, 11_153_936, 11_186_470, 15_000_000, 20_000_000,
          30_000_000, 40_000_000, 48_000_000]:
    syn = int((lr[:840] >= t).sum())
    anc = int((lr[840:] >= t).sum())
    print(f'{t:>12,}{syn:>16}{anc:>15}{syn+anc:>9}')

# 全局：最多同时「还要用」多少
ev = []
for w in range(889):
    if lr[w] >= 0:
        ev.append((first.get(w, 0), 1))
        ev.append((lr[w] + 1, -1))
ev.sort()
cur = mx = 0
at = 0
for p, d in ev:
    cur += d
    if cur > mx:
        mx, at = cur, p
print(f'\n按「首次写 → 最后读」定义的最大同时活跃 = {mx}（在 op {at:,}）')
print('（对比：声明的 Q = 889）')
