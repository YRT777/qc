"""找「紧邻且相同」的自逆门（X/CX/CCX/SWAP/CZ/CCZ/CSWAP）→ 可安全删除。"""
import sys, io
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

path = sys.argv[1]
c = km.Circuit.from_file(open(path,'rb'), format='kmb')
buf = io.StringIO(); c.to_file(buf, format='kmx')
lines = [l for l in buf.getvalue().split('\n') if l and not l.startswith(('REGISTER','APPEND'))]
del buf

SELFINV = {'X','CX','CCX','SWAP','CZ','CCZ','CSWAP'}
pairs = []
for i in range(len(lines)-1):
    a, b = lines[i], lines[i+1]
    if a == b:
        op = a.split(' ',1)[0]
        if op in SELFINV:
            pairs.append((i, a))
print(f'总 op = {len(lines):,}')
print(f'紧邻且相同（自逆门）= {len(pairs):,}')
from collections import Counter
cnt = Counter(p[1].split(' ',1)[0] for p in pairs)
for k,v in cnt.most_common():
    print(f'  {k}: {v:,}')
print()
if pairs:
    print('前 5 例:')
    for i,l in pairs[:5]:
        print(f'  L{i}: {l}')
