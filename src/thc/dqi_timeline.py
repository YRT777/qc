"""把 dqi 的 CCX 按出现顺序分 20 段，看每段的标签分布（画时间线）。"""
import sys, io, collections, re
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

path = sys.argv[1]
NBIN = 20
c = km.Circuit.from_file(open(path,'rb'), format='kmb')
buf = io.StringIO(); c.to_file(buf, format='kmx')

cur = 'start'
seq = []   # (idx, tag)
idx = 0
for line in buf.getvalue().split('\n'):
    if line.startswith('INFO_TAG'):
        m = re.search(r'"([^"]*)"', line)
        cur = m.group(1) if m else '?'
    elif line.startswith('CCX '):
        seq.append(cur); idx += 1
del buf

tot = len(seq)
print(f'总 CCX = {tot:,}，分 {NBIN} 段（每段 {tot//NBIN:,}）')
print()
for b in range(NBIN):
    lo = b*tot//NBIN; hi = (b+1)*tot//NBIN
    seg = seq[lo:hi]
    k = collections.Counter(seg).most_common(3)
    ks = ' | '.join(f'{n[:26]}:{c2}' for n,c2 in k)
    print(f'  段{b:>2} [{lo:>7,}-{hi:>7,}]  {ks}')
print()
# 每个标签的「首次出现位置」和「最后位置」
first = {}; last = {}
for i, t in enumerate(seq):
    if t not in first: first[t] = i
    last[t] = i
print('标签的时间跨度（按首次出现排序）:')
for t in sorted(first, key=lambda x: first[x])[:20]:
    print(f'  {t[:40]:<42} [{first[t]:>7,} .. {last[t]:>7,}]  占位 {last[t]-first[t]:>8,}')
