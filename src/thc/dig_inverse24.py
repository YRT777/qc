"""挖 inverse24 / inverse12 块内的操作构成，推断实现方式。"""
import sys, io, collections, re
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

path = sys.argv[1]
c = km.Circuit.from_file(open(path,'rb'), format='kmb')
buf = io.StringIO(); c.to_file(buf, format='kmx')

cur = 'start'
stats = collections.defaultdict(lambda: collections.Counter())   # tag -> op counts
quse = collections.defaultdict(set)                              # tag -> q ids used
samples = collections.defaultdict(list)
for line in buf.getvalue().split('\n'):
    if line.startswith('INFO_TAG'):
        m = re.search(r'"([^"]*)"', line)
        cur = m.group(1) if m else '?'
        continue
    if not line: continue
    op = line.split(' ',1)[0]
    stats[cur][op] += 1
    qs = re.findall(r'q(\d+)', line)
    if qs:
        for q in qs[:3]:
            quse[cur].add(int(q))
    if len(samples[cur]) < 2 and op in ('CCX','CX','R','SWAP','CSWAP','Z_POW'):
        samples[cur].append(line[:70])
del buf

for tag in sorted(stats, key=lambda t: -sum(stats[t].values())):
    if 'inverse' not in tag: continue
    s = stats[tag]
    tot = sum(s.values())
    qmin = min(quse[tag]) if quse[tag] else -1
    qmax = max(quse[tag]) if quse[tag] else -1
    print(f'=== {tag} ===')
    print(f'  总操作 {tot:,}，涉及的 q 范围 [{qmin}..{qmax}]（{len(quse[tag])} 个不同 q）')
    print(f'  操作构成: ' + ', '.join(f'{k}:{v:,}' for k,v in s.most_common(6)))
    for smp in samples[tag][:2]:
        print(f'    例: {smp}')
    print()
