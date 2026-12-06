"""遍历 Anthropic discovered 的紧凑 op tape，统计 kind 分布（正确版）。

OpRec 属性：kind / operands=((base,strides),...) / oc / cc / gate
Loop 属性：count / level / items
"""
import sys, os, collections

REPO = os.path.expanduser('~/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo')
sys.path.insert(0, REPO)
D = os.path.join(REPO, 'tasks/dqi-reed-solomon/circuits/discovered')
os.chdir(D); sys.path.insert(0, D)
import circuit
from uncompute.builder import Loop
from uncompute.compact import OpRec

KIND = ['X', 'Z', 'NEG', 'CX', 'CZ', 'SWAP', 'CCX', 'CCZ', 'R', 'HMR',
        'OXOR', 'BIT_INVERT', 'BIT_STORE0', 'BIT_STORE1']

b, TOF = circuit.build()
print('TOF =', TOF, ' peak =', b.peak_qubits)
cnt = collections.Counter()
has_oc = collections.Counter()
has_cc = collections.Counter()
has_gate = collections.Counter()
depths = collections.Counter()

def walk(items, mult, depth):
    for x in items:
        if isinstance(x, Loop):
            walk(x.items, mult * x.count, depth + 1)
        elif isinstance(x, OpRec):
            name = KIND[x.kind] if x.kind < 14 else str(x.kind)
            cnt[name] += mult
            if x.oc is not None: has_oc[name] += mult
            if x.cc is not None: has_cc[name] += mult
            if x.gate is not None: has_gate[name] += mult
            d = len(x.operands[0][1]) if x.operands else 0
            depths[d] += mult
        elif isinstance(x, tuple):
            # 9-tuple (kind, qa, qb, qt, ot, oc, rt, ct, cc)，空槽 = 2^64-1
            k = x[0]
            name = KIND[k] if k < 14 else str(k)
            cnt[name] += mult
            NO = (1 << 64) - 1
            if x[5] != NO: has_oc[name] += mult
            if x[8] != NO: has_cc[name] += mult
            depths[0] += mult
        else:
            raise TypeError(type(x))

walk(b._items, 1, 0)
tot = sum(cnt.values())
print()
print('=== kind 分布（展开后）===')
for k, v in cnt.most_common():
    extra = ''
    if has_oc[k]: extra += f'  oc={has_oc[k]:,}'
    if has_cc[k]: extra += f'  cc={has_cc[k]:,}'
    if has_gate[k]: extra += f'  gate={has_gate[k]:,}'
    print(f'  {str(k):12s} {v:>14,}{extra}')
print(f'  {"合计":12s} {tot:>14,}')
print()
print('=== 每个 op 的 loop depth ===')
for d, v in sorted(depths.items()):
    print(f'  depth {d}: {v:,}')
print()
print('=> Toffoli-like =', f"{cnt['CCX'] + cnt['CCZ']:,}", '(认证 442,397)')
print('=> Clifford =', f"{tot - cnt['CCX'] - cnt['CCZ']:,}", '(认证 124,823,679)')
print('=> NEG =', f"{cnt['NEG']:,}", ' OXOR =', f"{cnt['OXOR']:,}")
