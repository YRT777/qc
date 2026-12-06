"""测 CCX 的配对：如果大量 (a,b,c) 成对出现，说明 forward/reverse 各一遍 → 可用 MBU 省掉 reverse。"""
import sys, io, collections
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

path = sys.argv[1]
c = km.Circuit.from_file(open(path,'rb'), format='kmb')
buf = io.StringIO(); c.to_file(buf, format='kmx')
ccx = []
for line in buf.getvalue().split('\n'):
    if line.startswith('CCX '):
        p = line.split()
        ccx.append((p[1], p[2], p[3]))
del buf

print(f'CCX 总数 = {len(ccx):,}')
cnt = collections.Counter(ccx)
dup_total = sum(n for n in cnt.values() if n >= 2)
uniq_pairs = sum(1 for n in cnt.values() if n == 2)
uniq_4 = sum(1 for n in cnt.values() if n == 4)
print(f'唯一 (a,b,c) 三元组 = {len(cnt):,}')
print(f'出现 >=2 次的三元组总次数 = {dup_total:,}（占 {dup_total/len(ccx)*100:.1f}%）')
print(f'  其中恰好 2 次: {uniq_pairs:,} 个三元组')
print(f'  其中恰好 4 次: {uniq_4:,} 个')
print()
print('出现次数分布:')
hist = collections.Counter(cnt.values())
for k in sorted(hist)[:8]:
    print(f'  {k} 次: {hist[k]:,} 个三元组（{k*hist[k]:,} 个门）')
print()
# 关键：检查「成对的 CCX 是否相邻或「镜像」」
# 简化：看「第 i 个 CCX 和第 i+1 个是否完全相同」（就地配对 = 立刻反计算）
adj_same = sum(1 for i in range(len(ccx)-1) if ccx[i] == ccx[i+1])
print(f'相邻两个完全相同（就地配对）: {adj_same:,}')
# 看「前半 vs 后半」是否镜像（reverse pass）
n = len(ccx)//2
fwd = ccx[:n]; rev = ccx[n:][::-1]
mirror = sum(1 for a,b in zip(fwd, rev) if a==b)
print(f'前一半 vs 后一半逆序 相同的比例: {mirror}/{(len(fwd))} = {mirror/max(1,len(fwd))*100:.1f}%')
