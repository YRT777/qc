"""统计 Anthropic discovered 电路的 op kind 分布（用他的 builder 直接拿 _items）。"""
import sys, os, collections

REPO = os.path.expanduser('~/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo')
sys.path.insert(0, REPO)
D = os.path.join(REPO, 'tasks/dqi-reed-solomon/circuits/discovered')
os.chdir(D)
sys.path.insert(0, D)
import circuit

KIND = ['X', 'Z', 'NEG', 'CX', 'CZ', 'SWAP', 'CCX', 'CCZ', 'R', 'HMR',
        'OXOR', 'BIT_INVERT', 'BIT_STORE0', 'BIT_STORE1']

b, TOF = circuit.build()
print('TOF =', TOF)
from uncompute.builder import Loop
NO = (1 << 64) - 1
cnt = collections.Counter()
cond = collections.Counter()
n = 0
nloop = 0
def walk(items, mult):
    global n, nloop
    for x in items:
        if isinstance(x, Loop):
            nloop += 1
            walk(x.items, mult * x.count)
        else:
            k = x[0]
            cnt[KIND[k] if k < 14 else k] += mult
            if x[5] != NO: cond['oc'] += mult
            if x[8] != NO: cond['cc'] += mult
            n += mult
walk(b._items, 1)
print('Loop 对象 =', nloop)

print('总 op =', f'{n:,}')
print()
print('=== kind 分布 ===')
for k, v in cnt.most_common():
    print(f'  {str(k):14s} {v:>14,}')
print()
print('=== 条件使用 ===')
print('  oc（outcome 条件） =', f"{cond['oc']:,}")
print('  cc（classical bit 条件） =', f"{cond['cc']:,}")
print()
print('=> Toffoli-like =', f"{cnt['CCX'] + cnt['CCZ']:,}", '(认证 442,397)')
print('=> NEG =', f"{cnt['NEG']:,}", ' OXOR =', f"{cnt['OXOR']:,}", '  (kmx 可能没有这两个)')
print('=> peak qubits =', b.peak_qubits)
