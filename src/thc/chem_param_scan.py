"""扫 (R,B,C) 找 chem 的 T_total 最小（纯公式，不等验证）。"""
import sys, itertools
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/verifiers')
from dfthcsos.scoreinfra.costs_prepare import SpinFreeData_V1

N = 76; chi = 10; beta = 8

def T_total(R,B,C):
    d = SpinFreeData_V1(R=R, B=B, C=C, N=N, chi=chi, beta=beta)
    o = d.outer_state_prep(); i = d.inner_state_prep(); g = d.givens_rotations()
    return o+i+g, o, i, g

cur = T_total(65,60,60)
print(f'当前 (R,B,C)=(65,60,60): T_total={cur[0]:,}（outer={cur[1]:,}, inner={cur[2]:,}, givens={cur[3]:,}）')
print()
best = (10**9, None)
cands = []
for R in range(20, 121, 1):
    for B in range(20, 121, 1):
        for C in range(20, 121, 1):
            try:
                t = T_total(R,B,C)
            except Exception:
                continue
            if t[0] < best[0]:
                best = (t[0], (R,B,C), t)
            if t[0] < cur[0]:
                cands.append((t[0], (R,B,C)))
cands.sort()
print(f'比当前更小的组合数: {len(cands):,}')
print(f'最优: (R,B,C)={best[1]} → T_total={best[0]:,}（outer={best[2][1]:,}, inner={best[2][2]:,}, givens={best[2][3]:,}）')
print(f'⇒ 省 {cur[0]-best[0]:,}（{(1-best[0]/cur[0])*100:.1f}%）')
print()
print('前 8 个候选（T 从小到大）:')
for t, p in cands[:8]:
    print(f'  (R,B,C)={p}: T={t:,}  (省 {(1-t/cur[0])*100:.1f}%)')
