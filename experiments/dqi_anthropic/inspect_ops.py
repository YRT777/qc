"""看 uncompute/ops.py 的 op 表示（有没有可读的文本格式 / __str__）。"""
R = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo'
txt = open(R + '/uncompute/ops.py', encoding='utf-8', errors='replace').read()

print('=== module docstring（前 1500 字）===')
print(txt[:1500])
print()
import re
print('=== 顶层定义 ===')
for m in re.finditer(r'^(class|def)\s+(\w+)', txt, re.M):
    print(' ', m.group(1), m.group(2))
print()
print('=== 有没有 __str__ / to_text / render ===')
for kw in ('__str__', 'to_text', 'render', 'def text', 'mnemonic'):
    print(f'  {kw}: {txt.count(kw)} 次')
