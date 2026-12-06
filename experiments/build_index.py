"""从 docs/*.md 自动生成 INDEX.md：每篇一行「编号 | 标题 | 首条结论」。

用途：开工前只读 INDEX.md（1 分钟），不用读 135 篇。
规则：结论取「第一个 ⇒ 开头的行」或「第一个表格的第一行」；都没有就留空。
"""
from pathlib import Path
import re

QC = Path('/Users/yurentao/Documents/分析/kaggle/QC')
DOCS = QC / 'docs'
OUT = DOCS / 'INDEX.md'

rows = []
for p in sorted(DOCS.glob('*.md')):
    if p.name == 'INDEX.md':
        continue
    txt = p.read_text(encoding='utf-8', errors='replace')
    lines = txt.split('\n')

    # 标题：优先第一个 # 标题，否则文件名
    title = None
    for l in lines[:6]:
        if l.startswith('# '):
            title = l[2:].strip()
            break
    if not title:
        title = p.stem

    # 结论：第一个「⇒」开头的行，截断 90 字
    concl = ''
    for l in lines:
        s = l.strip()
        if s.startswith('**⇒') or s.startswith('⇒') or s.startswith('**⇒'):
            c = re.sub(r'^[\*\s⇒]+', '', s)
            concl = c[:90]
            break
    if not concl:
        # 退回：第一个表格数据行
        for l in lines:
            s = l.strip()
            if s.startswith('|') and '---' not in s and not s.startswith('| #') and not s.startswith('| 项'):
                cells = [c.strip() for c in s.strip('|').split('|')]
                concl = ' / '.join(c for c in cells if c)[:90]
                break

    num = p.stem.split('_')[0]
    rows.append((num, p.name, title, concl))

def numkey(r):
    try:
        return (0, int(r[0]))
    except ValueError:
        return (1, r[0])

rows.sort(key=numkey)

out = ['# QC docs 索引（自动生成，勿手改）', '',
       f'> 生成脚本：`experiments/build_index.py` ｜ 共 {len(rows)} 篇', '',
       '**开工前必读这个文件（不是 135 篇文档）。**', '',
       '## 全部文档', '',
       '| # | 标题 | 首条结论 |', '|---|---|---|']
for num, fname, title, concl in rows:
    t = title.replace('|', '\\|')[:60]
    c = concl.replace('|', '\\|')
    out.append(f'| [{num}]({fname}) | {t} | {c} |')

OUT.write_text('\n'.join(out) + '\n', encoding='utf-8')
print(f'✓ 生成 {OUT}（{len(rows)} 篇）')
print(f'  大小 {OUT.stat().st_size:,} 字节')
print()
print('预览前 8 行表格：')
for l in out[8:16]:
    print(' ', l[:150])
