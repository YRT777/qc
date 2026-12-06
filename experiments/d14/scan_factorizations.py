"""扫 atlas 全部 272 个 chem 分解：用成本模型算 Q 与 T，按 T×Q 排序。

T = angles(2×家族 T_sum) + inner(R,B,C) + givens(2(N-1)(2brot-1)) + outer
Q = 124 + max(outer_temp, inner_temp, angles_temp)
"""
import csv, json, sys
from pathlib import Path
import numpy as np

ATLAS = Path('/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/d_asteriospanoras_qcc-circuit-atlas')
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/verifiers/dfthcsos')
from scoreinfra.costs_prepare import SpinFreeData_V1

# 家族表：npz -> 家族信息
fams = list(csv.DictReader(open(ATLAS / 'families.csv', encoding='utf-8')))
by_npz = {}
for r in fams:
    npz = r['npz_sha12'].strip()
    if not npz:
        continue
    try:
        n = int(r['n_loaders'] or 0)
        ts = int(r['toffoli_static_sum'] or 0)
    except ValueError:
        continue
    ks = r['angle_ks'].strip()
    if n != 15 or ks != ';'.join(str(i) for i in range(15)):
        continue
    if n == 0 or ts == 0:
        continue
    by_npz.setdefault(npz, []).append((n, ts, r['family_id']))

rows = []
files = sorted(ATLAS.glob('factorizations/*.npz'))
print(f'分解文件 {len(files)} 个')
for f in files:
    npz = f.stem
    if npz not in by_npz:
        continue
    try:
        z = np.load(f, allow_pickle=True)
        W = z['W']
        if W.ndim != 3:
            continue
        R, B, C = W.shape
        N = int(z['U'].shape[2]) if 'U' in z else 76
    except Exception:
        continue
    try:
        m = SpinFreeData_V1(R=int(R), B=int(B), C=int(C), N=N, chi=10, beta=8)
        ot = m.outer_state_prep(); it = m.inner_state_prep(); gv = m.givens_rotations()
        oq = m.outer_state_prep_qubit_cost(); iq = m.inner_state_prep_qubit_cost()
        temp = max(oq['temporary'], iq['temporary'], 77)
        nonangle_t = ot + it + gv
    except Exception:
        continue
    for n, ts, fam in by_npz[npz]:
        T = 2 * ts + nonangle_t
        Q = 124 + temp
        rows.append((T * Q, T, Q, npz, n, ts, R, B, C, fam))

rows.sort()
print(f'\n可比较的家族 {len(rows)} 个\n')
print(f"{'T×Q':>16} {'T':>8} {'Q':>5} {'R,B,C':>12} {'loaders':>8}  家族")
for c, T, Q, npz, n, ts, R, B, C, fam in rows[:12]:
    print(f'  {c:>14,} {T:>8,} {Q:>5} ({R},{B},{C})'.ljust(46) + f'{n:>8}  {fam[:34]}')
print()
print(f"我们（ahoirg/heliosli npz，T=14,738, Q=427）⇒ T×Q = {14738*427:,}")
