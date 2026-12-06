"""逆向 891Q 的 BM 阶段：看它怎么「覆写」S 的空间。

BM 阶段从 1,547,295 行附近开始（q800 首次出现）。
打印那附近的 op 序列，找「读 S / 写 σ」的模式。
"""
import sys, io, re
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

PATH = '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v11_final/dqi.kmb'
c = km.Circuit.from_file(open(PATH, 'rb'), format='kmb')
buf = io.StringIO()
c.to_file(buf, format='kmx')
text = buf.getvalue()
del buf
lines = text.split('\n')
print(f'总行 {len(lines):,}')

# 找 INFO_TAG 的位置（BM 阶段的标签）
print('\n=== INFO_TAG（前 20 个）===')
cnt = 0
for i, l in enumerate(lines):
    if l.startswith('INFO_TAG'):
        m = re.search(r'"([^"]*)"', l)
        print(f'  L{i:,}: {m.group(1) if m else "?"}')
        cnt += 1
        if cnt >= 20:
            break

# 打印 BM 起始附近（1,547,200 - 1,547,400）
print('\n=== BM 阶段起始附近（1,547,200 - 1,547,400）===')
for i in range(1547200, min(1547400, len(lines))):
    l = lines[i]
    if l and not l.startswith(('REGISTER', 'APPEND')):
        print(f'  L{i:,}: {l}')
