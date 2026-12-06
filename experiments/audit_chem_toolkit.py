"""审查：今天做的 chem toolkit 相关，之前有没有记录过。"""
import glob, os

QC = '/Users/yurentao/Documents/分析/kaggle/QC'
files = sorted(glob.glob(QC + '/docs/*.md')) + [QC + '/MEMORY.md']

# 今天的文档编号（自己写的，排除）
today = {'122','123','124','125','126','127','128','129','130','131','132','133'}

kws = ['dfthcsos_8p5558', 'reproduce.py', 'certificate_rebuild', '8.5558', '8.556',
       'rebuild_family', 'dfthc_math', 'toolkit', 'mrmeows_open', 'sources/dfthcsos']

print('=== 含「chem toolkit」相关关键词的文档 ===')
for p in files:
    name = os.path.basename(p)
    num = name.split('_')[0] if name[0].isdigit() else 'MEMORY'
    try:
        txt = open(p, encoding='utf-8', errors='replace').read()
    except Exception:
        continue
    hits = [k for k in kws if k in txt]
    if hits:
        mark = ' ← 今天写的' if num in today else ''
        print(f'{name:<50} {hits}{mark}')
