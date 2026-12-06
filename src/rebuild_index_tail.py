"""把 INDEX.md 里缺的编号补上：标题取一级标题，摘要取第一句有内容的行。"""
import re, pathlib
D = pathlib.Path('docs')
idx = D / 'INDEX.md'
txt = idx.read_text(encoding='utf-8')
have = {int(m) for m in re.findall(r'\| \[(\d{3})\]', txt)}
rows = []
for f in sorted(D.glob('[0-9][0-9][0-9]_*.md')):
    n = int(f.name[:3])
    if n in have: continue
    body = f.read_text(encoding='utf-8').splitlines()
    title = next((l.lstrip('# ').strip() for l in body if l.startswith('# ')), f.stem)
    summary = ''
    for l in body[1:]:
        s = l.strip().strip('>').strip()
        s = re.sub(r'^\**|作废|^\*+', '', s)
        if len(s) > 18 and not s.startswith(('|', '-', '`', '#')):
            summary = re.sub(r'\*+', '', s)[:90]
            break
    rows.append(f'| [{n}]({f.name}) | **{title[:34]}** | {summary} |')
if rows:
    txt = txt.rstrip('\n') + '\n' + '\n'.join(rows) + '\n'
    idx.write_text(txt, encoding='utf-8')
print(f'补了 {len(rows)} 条')
