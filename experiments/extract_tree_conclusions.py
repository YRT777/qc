"""提取 docs/54-92（树形解码器系列）+ 96 的结论行，一次看完。"""
from pathlib import Path
import re

D = Path('/Users/yurentao/Documents/分析/kaggle/QC/docs')

def key(p):
    n = p.stem.split('_')[0]
    try:
        return int(n)
    except ValueError:
        return 9999

files = [p for p in D.glob('*.md') if p.stem.split('_')[0].isdigit()]
files = sorted(files, key=key)
targets = [p for p in files if 54 <= key(p) <= 96]

for p in targets:
    txt = p.read_text(encoding='utf-8', errors='replace')
    lines = txt.split('\n')
    title = next((l[2:].strip() for l in lines[:5] if l.startswith('# ')), p.stem)
    # 取前 3 条 ⇒ 行
    concl = []
    for l in lines:
        s = l.strip()
        if s.startswith('**⇒') or s.startswith('⇒'):
            c = re.sub(r'^[\*\s⇒]+', '', s).replace('**', '')
            concl.append(c[:100])
        if len(concl) >= 2:
            break
    print(f'[{key(p):>3}] {title[:52]}')
    for c in concl:
        print(f'      ⇒ {c}')
    if not concl:
        print('      （无 ⇒ 结论行）')
