"""dqi 的 Toffoli 画像：按区域（每 2M op）和目标 wire 分组。"""
import re, collections

QRE = re.compile(r'\bq(\d+)\b')
TOF = {'CCX', 'CCZ', 'CSWAP'}

path = 'experiments/d14/dqi_v28.kmx'
by_region = collections.Counter()
by_target = collections.Counter()
by_type = collections.Counter()
n = 0
with open(path, encoding='utf-8') as f:
    for l in f:
        s = l.strip()
        if not s or s.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
            continue
        t = s.split(); op = t[0]
        if op in TOF:
            q = [int(v) for v in QRE.findall(s)]
            by_region[n // 2_000_000] += 1
            by_type[op] += 1
            if len(q) == 3:
                by_target[q[2]] += 1
        n += 1

tot = sum(by_region.values())
print(f"总 ops={n:,}  Toffoli={tot:,}")
print(f"类型: {dict(by_type)}")
print(f"\n按区域（每 2M op）:")
for r in sorted(by_region):
    print(f"  op {r*2:>2}M–{(r+1)*2:>2}M: {by_region[r]:>8,}  ({by_region[r]/tot*100:>5.1f}%)")
print(f"\nToffoli 最集中的目标 wire（前 12）:")
for w, c in by_target.most_common(12):
    print(f"  q{w}: {c:>7,}")
print(f"\n被写过 Toffoli 的 wire 数: {len(by_target)} / 889")
