"""P1：提取 dqi 的 aligned_route 段，看它到底是什么（18,235 个 CCX）。"""
import sys, io, collections
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

PATH = '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v11_final/dqi.kmb'
c = km.Circuit.from_file(open(PATH, 'rb'), format='kmb')
buf = io.StringIO(); c.to_file(buf, format='kmx')

cur = 'start'
tag_ops = collections.defaultdict(collections.Counter)   # tag -> op counts
tag_ccx = collections.defaultdict(list)                  # tag -> [ccx lines]
tag_range = collections.defaultdict(lambda: [10**9, -1])
idx = 0
for line in buf.getvalue().split('\n'):
    if not line: continue
    if line.startswith('INFO_TAG'):
        import re
        m = re.search(r'"([^"]*)"', line)
        cur = m.group(1) if m else '?'
        continue
    op = line.split(' ', 1)[0]
    tag_ops[cur][op] += 1
    if op == 'CCX' and len(tag_ccx[cur]) < 3000:
        tag_ccx[cur].append(line)
    if 'aligned_route' in cur:
        tag_range[cur][0] = min(tag_range[cur][0], idx); tag_range[cur][1] = max(tag_range[cur][1], idx)
    idx += 1
del buf

print('=== aligned_route 相关标签 ===')
for t in tag_ops:
    if 'aligned_route' in t:
        s = tag_ops[t]
        print(f'{t}')
        print(f'  操作构成: ' + ', '.join(f'{k}:{v:,}' for k, v in s.most_common(8)))
        print(f'  CCX 示例（前 10）:')
        for l in tag_ccx[t][:10]:
            print(f'    {l}')
        print()
