"""审计：重跑每个积木脚本，核对文档里声称的 T 数字。"""
import subprocess, re, sys

SCRIPTS = [
    ('and_template.py', None),
    ('and6.py', 5),
    ('and11_v2.py', 11),
    ('cccx.py', 2),
    ('or_tree.py', 3),
    ('bm4_full.py', None),
    ('bm4_v7.py', 568),
    ('bm4_v8.py', 584),
]

PY = '/Users/yurentao/.workbuddy/binaries/python/versions/3.13.12/bin/python3'
BASE = '/Users/yurentao/Documents/分析/kaggle/QC'
print(f'{"脚本":<24} {"声称":<8} {"实测":<30} {"判定"}')
print('-'*80)
for name, claimed in SCRIPTS:
    try:
        r = subprocess.run([PY, f'src/thc/{name}'], cwd=BASE, capture_output=True, text=True, timeout=180)
        out = r.stdout + r.stderr
        # 抓 T= 或 T = 的数字
        m = re.findall(r'T\s*=\s*(\d+)', out)
        vals = m if m else ['?']
        verdict = '—'
        if claimed and m:
            verdict = 'OK' if str(claimed) in m else f'MISMATCH(声称{claimed})'
        print(f'{name:<24} {str(claimed) if claimed else "—":<8} {str(m[:4]):<30} {verdict}')
    except Exception as e:
        print(f'{name:<24} {str(claimed) if claimed else "—":<8} ERROR: {str(e)[:30]}')
