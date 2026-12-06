"""从 dqi.kmb 的 INFO_TAG 提取「每个 phase 的 CCX 数」——用于和 Anthropic 的分解对比。"""
import sys, io, collections, re
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

path = sys.argv[1]
c = km.Circuit.from_file(open(path,'rb'), format='kmb')
print(f'Q={c.num_qubits}, 总操作≈{c.num_ops if hasattr(c,"num_ops") else "?"}')

buf = io.StringIO(); c.to_file(buf, format='kmx')
txt = buf.getvalue()
print(f'kmx 长度 {len(txt)/1e6:.0f} MB')

# 逐行扫：当前标签 + 累计 CCX
cur = '(none)'; ccx = collections.Counter(); tags = collections.Counter()
for line in txt.split('\n'):
    if not line: continue
    op = line[:8]
    if line.startswith('INFO_TAG'):
        m = re.search(r'"([^"]*)"', line)
        cur = m.group(1) if m else line
        tags[cur] += 1
    elif line.startswith('CCX '):
        ccx[cur] += 1
del txt

print(f'\n标签数 = {len(tags)}, 总 CCX = {sum(ccx.values()):,}')
print(f'{"phase":<40}{"CCX":>9}{"占比":>8}')
print('-'*60)
tot = sum(ccx.values())
for name, n in ccx.most_common(30):
    print(f'{name[:38]:<40}{n:>9,}{n/tot*100:>7.1f}%')
