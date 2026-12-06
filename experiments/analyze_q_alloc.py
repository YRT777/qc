"""逆向 891Q 的 wire 分配：找「生命周期不重叠」的 wire 组（可以共享）。

方法：
1. 读 kmb → kmx（流式，不存全文）
2. 统计每个 wire 的「首次出现行号」和「末次出现行号」
3. 找「生命周期完全不重叠」的 wire 对（可以共享同一物理比特）
4. 特别看：syn 段（应该是 q0..q839 这类连续编号）和 σ/B 的可能位置
"""
import sys, io, re
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

PATH = '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v11_final/dqi.kmb'
c = km.Circuit.from_file(open(PATH, 'rb'), format='kmb')
print(f'Q = {c.num_qubits}')

buf = io.StringIO()
c.to_file(buf, format='kmx')
text = buf.getvalue()
del buf
lines = text.split('\n')
print(f'总行 = {len(lines):,}')

# 统计每个 wire 的 首次/末次 行号
first = {}
last = {}
pat = re.compile(r'q(\d+)')
for i, line in enumerate(lines):
    if not line or line.startswith(('REGISTER', 'APPEND', 'INFO_TAG', 'BIT', 'NUM', 'PUSH', 'POP')):
        # 兼容「BIT_STORE b5」这种
        pass
    for m in pat.finditer(line):
        w = int(m.group(1))
        if w not in first:
            first[w] = i
        last[w] = i
    if i % 10000000 == 0 and i:
        print(f'  ... {i:,} 行')

print(f'出现的 wire 数 = {len(first)}')
# 生命周期长度
lens = sorted(((last[w] - first[w], w) for w in first), reverse=True)
print('\n=== 生命周期最长的 5 个 ===')
for L, w in lens[:5]:
    print(f'  q{w}: {first[w]:,} → {last[w]:,}（{L:,} 行）')
print('\n=== 生命周期最短的 5 个 ===')
for L, w in lens[-5:]:
    print(f'  q{w}: {first[w]:,} → {last[w]:,}（{L:,} 行）')

# 关键：看「前 100 个 wire」和「后 100 个 wire」的生命周期分布
print('\n=== 按 wire 编号分段的生命周期（每 100 个一段）===')
import collections
for base in range(0, c.num_qubits, 100):
    seg = [w for w in first if base <= w < base + 100]
    if not seg:
        continue
    avg_len = sum(last[w] - first[w] for w in seg) / len(seg)
    avg_first = sum(first[w] for w in seg) / len(seg)
    print(f'  q{base}..q{base+len(seg)-1}: 平均首次 {avg_first:>12,.0f}  平均生命 {avg_len:>12,.0f}')
