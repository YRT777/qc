"""看 uncompute/compact.py 里 write_stream / _write_flat 的签名和格式说明。"""
R = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo'
txt = open(R + '/uncompute/compact.py', encoding='utf-8', errors='replace').read()

for fn in ('write_stream', '_write_flat', 'write_compact'):
    i = txt.find('def ' + fn)
    if i < 0:
        print('(not found)', fn)
        continue
    print('=' * 25, fn)
    print(txt[i:i + 800])
    print()

# 也看模块级 docstring
print('=' * 25, 'module docstring')
print(txt[:600])
