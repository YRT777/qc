"""从 atlas 组装一个 chem 家族并交给官方 verifier。"""
import csv, subprocess, sys
from pathlib import Path
import kickmix as km

ATLAS = Path('data/raw/public_parts/d14_atlas')
OUT = Path('experiments/d14/chem_atak')
NPZ_SHA = sys.argv[1] if len(sys.argv) > 1 else '328cedb09883'

rows = list(csv.DictReader(open(ATLAS / 'families.csv', encoding='utf-8')))
cand = [r for r in rows if r['npz_sha12'] == NPZ_SHA and int(r['n_loaders'] or 0) == 15]
if not cand:
    print('没找到 15-loader 家族'); sys.exit(1)
r = cand[0]
print(f"家族: {r['family_id'][:60]}")
print(f"  n_loaders={r['n_loaders']} T_sum={r['toffoli_static_sum']} Qmax={r['qubits_max']}")

pairs = []
for item in r['loader_sha12s'].split(';'):
    k, sha = item.split(':')
    pairs.append((int(k), sha))
print(f"  角度号: {[k for k, _ in pairs]}")

OUT.mkdir(parents=True, exist_ok=True)
for k, sha in pairs:
    src = ATLAS / 'kmx/chemistry/loaders' / f'{sha}.kmx'
    c = km.Circuit.from_file(src)
    c.to_file(OUT / f'angle_k_{k}.kmb', format='kmb')
print(f"  已转换 {len(pairs)} 个 loader")

import shutil
shutil.copy2(ATLAS / 'factorizations' / f'{NPZ_SHA}.npz', OUT / 'submission.npz')
print(f"  npz 已复制")

tot = 0
for k, _ in pairs:
    c = km.Circuit.from_file(OUT / f'angle_k_{k}.kmb')
    tot += c.operation_statistics().num_toffoli_like
print(f"  实测 loader T 合计 = {tot:,}")
