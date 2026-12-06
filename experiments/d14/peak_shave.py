"""invsqrt 削峰可行性：找峰值 op，再看峰值之后每根 live qubit 还剩多少工作。

若能证明某根 qubit 在峰值之后的全部工作都与「峰值之后才出生的 qubit」无关，
那部分工作可以提前到峰值之前 ⇒ 该 qubit 在峰值前死掉 ⇒ Q 46→45，且 T 不变。
"""
import re, collections, bisect

QRE = re.compile(r'\bq(\d+)\b')
KILL = {'R', 'HMR'}

path = '/tmp/inv1550.kmx'
ops = []            # (op, [qubits])
for l in open(path, encoding='utf-8'):
    s = l.strip()
    if not s or s.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
        continue
    t = s.split()
    ops.append((t[0], [int(x[1:]) for x in t[1:] if x.startswith('q')]))

n = len(ops)
# 每根 wire 的事件（写/读/清零）
ev = collections.defaultdict(list)
for i, (op, qs) in enumerate(ops):
    for q in qs:
        ev[q].append((i, op in KILL))

# 活跃区间：从 (上次清零+1) 或首次出现，到 (下次清零) 或最后出现
ivals = []      # (start, end, wire)
for w, e in ev.items():
    ks = [i for i, (p, k) in enumerate(e) if k]
    if not ks:
        ivals.append((e[0][0], e[-1][0], w))
        continue
    bounds = [(-1, ks[0])] + [(a, b) for a, b in zip(ks, ks[1:])] + [(ks[-1], len(e))]
    for a, b in bounds:
        seg = e[a + 1:b]
        if seg:
            ivals.append((seg[0][0], seg[-1][0], w))

pts = []
for s, t, w in ivals:
    pts.append((s, 1)); pts.append((t + 1, -1))
pts.sort()
cur = mx = 0
at = 0
for p, d in pts:
    cur += d
    if cur > mx:
        mx, at = cur, p
print(f'ops={n:,}  wire 数={len(ev)}  峰值活跃 = {mx}（在 op {at:,}）')

live = [w for s, t, w in ivals if s <= at <= t]
print(f'峰值时活跃的 {len(live)} 根: {sorted(live)}')

# 峰值之后每根的剩余工作
print(f'\n{"wire":>5}{"区间末":>9}{"峰值后 op 数":>13}{"其中 Toffoli":>13}')
rows = []
for w in live:
    end = max(t for s, t, ww in ivals if ww == w)
    rem_ops = [i for i in range(at, end + 1) if w in ops[i][1]]
    tof = sum(1 for i in rem_ops if ops[i][0] in ('CCX', 'CCZ', 'CSWAP'))
    rows.append((len(rem_ops), tof, end, w))
rows.sort()
for cnt, tof, end, w in rows[:10]:
    print(f'  q{w:<4}{end:>9}{cnt:>13}{tof:>13}')
