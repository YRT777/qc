"""打印 SIGNATURES（每个 OpKind 用哪些 slot），用于构造 kmx 行。"""
import sys
R = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo'
sys.path.insert(0, R)
import uncompute.ops as O

print('NO_* 哨兵值:')
for n in dir(O):
    if n.startswith('NO_'):
        print(f'  {n} = {getattr(O, n)}')
print()

print('SIGNATURES:')
sig = getattr(O, 'SIGNATURES', None)
if sig is None:
    print('  (no SIGNATURES)')
else:
    for k, v in sig.items():
        print(f'  {k}: {v}')
print()

print('gate_class / promoted_kind 存在:', hasattr(O,'gate_class'), hasattr(O,'promoted_kind'))
# 看 X 的签名
if sig:
    print()
    print('单个例子 X:', sig.get(O.OpKind.X))
