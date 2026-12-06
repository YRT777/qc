"""把「主题 → 编号速查」从 MEMORY 末尾移到「绝对边界」之后（确保不被截断）。"""
from pathlib import Path

M = Path('/Users/yurentao/Documents/分析/kaggle/QC/MEMORY.md')
txt = M.read_text(encoding='utf-8')

MARK = '## 🔒🔒🔒 主题 → 编号速查'
i = txt.find(MARK)
if i < 0:
    raise SystemExit('没找到速查表')

block = txt[i:].rstrip() + '\n'
txt = (txt[:i]).rstrip() + '\n'

# 插入点：§1 之前
anchor = '## §1 赛题与指标'
j = txt.find(anchor)
if j < 0:
    raise SystemExit('没找到 §1')

new = txt[:j] + block + '\n---\n\n' + txt[j:]
M.write_text(new, encoding='utf-8')
print(f'✓ 速查表已移到 §1 之前（原 {len(txt)} → 新 {len(new)}）')
print()
print('=== MEMORY 前 12 个 ## 标题 ===')
for k, l in enumerate(new.split('\n'), 1):
    if l.startswith('## '):
        print(f'  L{k}: {l[:70]}')
        if k > 200:
            break
