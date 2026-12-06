"""chem 的 (R,B,C) 全景扫描：这次把「表行数」纳入，因为 loader 成本 ∝ 行数。

T_angles  = 2 × 15 × (rows / 4.5)   ≈ 6.67 × rows      （实测校准：rows=1220 ⇒ 8,140）
T_na      = outer + inner + givens   （SpinFreeData_V1）
T_total   = T_angles + T_na
Q_total   = 124 + max(outer_tmp, inner_tmp, 77)
cost      = λ × T × Q            （λ 取 46.8974，各 shape 略差但量级一致）
"""
import sys, glob, collections
import numpy as np

sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/verifiers/dfthcsos')
from scoreinfra.costs_prepare import SpinFreeData_V1

LAM = 46.8974
N = 76

files = glob.glob('/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/'
                  'd_asteriospanoras_qcc-circuit-atlas/factorizations/*.npz')
shapes = collections.Counter()
for f in files:
    try:
        z = np.load(f, allow_pickle=True)
        if 'W' in z:
            shapes[z['W'].shape] += 1
    except Exception:
        pass
print(f'扫描 {len(shapes)} 个不同 (R,B,C)\n')

rows = []
for (R, B, C), cnt in shapes.items():
    try:
        m = SpinFreeData_V1(R=int(R), B=int(B), C=int(C), N=N, chi=10, beta=8)
        t_na = m.outer_state_prep() + m.inner_state_prep() + m.givens_rotations()
        oq = m.outer_state_prep_qubit_cost(); iq = m.inner_state_prep_qubit_cost()
        temp = max(oq['temporary'], iq['temporary'], 77)
        Q = 124 + temp
    except Exception:
        continue
    tbl_rows = R * B + N
    t_ang = 6.67 * tbl_rows
    T = t_ang + t_na
    cost = LAM * T * Q
    rows.append((cost, T, Q, t_na, t_ang, tbl_rows, (R, B, C), cnt))

rows.sort()
print(f"{'cost':>16}{'T 总':>9}{'Q':>5}{'T_na':>7}{'T_ang':>8}{'行数':>6}  (R,B,C)      出现")
for cost, T, Q, tna, tang, nr, s, c in rows[:12]:
    mark = ' ← 我们' if s == (8, 143, 44) else ''
    print(f'  {cost:>14,.0f}{T:>9,.0f}{Q:>5}{tna:>7,}{tang:>8,.0f}{nr:>6}  {str(s):<14} {c}{mark}')

ours = [r for r in rows if r[6] == (8, 143, 44)][0]
print(f'\n我们 (8,143,44)：cost={ours[0]:,.0f}  T={ours[1]:,.0f}  Q={ours[2]}')
best = rows[0]
print(f'最优 {best[6]}：cost={best[0]:,.0f}  T={best[1]:,.0f}  Q={best[2]}')
print(f'⇒ 比值 {best[0]/ours[0]:.4f}（{(best[0]/ours[0]-1)*100:+.2f}%）')
