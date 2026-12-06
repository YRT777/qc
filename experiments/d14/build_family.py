"""组装 atlas 里指定 npz + 指定 loader 列表的 chem 家族。"""
import csv, sys, shutil
from pathlib import Path
import kickmix as km

ATLAS = Path('/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/d14_atlas')
NPZ = sys.argv[1]
OUT = Path(sys.argv[2])
WANT_N = int(sys.argv[3]) if len(sys.argv) > 3 else None

rows = list(csv.DictReader(open(ATLAS / 'families.csv', encoding='utf-8')))
cand = [r for r in rows if r['npz_sha12'] == NPZ and r['loader_sha12s'].strip()]
if WANT_N:
    cand = [r for r in cand if int(r['n_loaders'] or 0) == WANT_N]
if not cand:
    print('没找到'); sys.exit(1)
r = cand[0]
pairs = []
for item in r['loader_sha12s'].split(';'):
    k, sha = item.split(':')
    pairs.append((int(k), sha))
print(f"家族 {r['family_id'][:50]}")
print(f"  n_loaders={len(pairs)} angles={sorted(k for k,_ in pairs)}")

OUT.mkdir(parents=True, exist_ok=True)
tot = 0
for k, sha in pairs:
    src = ATLAS / 'kmx/chemistry/loaders' / f'{sha}.kmx'
    c = km.Circuit.from_file(src)
    tot += c.operation_statistics().num_toffoli_like
    c.to_file(OUT / f'angle_k_{k}.kmb', format='kmb')
shutil.copy2(ATLAS / 'factorizations' / f'{NPZ}.npz', OUT / 'submission.npz')
print(f"  loader T 合计 = {tot:,}  （2 遍 = {2*tot:,}）")
