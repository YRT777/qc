"""dqi 的 CCX 段分布：能否整块替换乘法器？"""
import sys, io, collections
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

path = sys.argv[1]
c = km.Circuit.from_file(open(path,'rb'), format='kmb')
buf = io.StringIO(); c.to_file(buf, format='kmx')
lines = [l for l in buf.getvalue().split('\n')
         if l.strip() and not l.startswith(('REGISTER','APPEND'))]
del buf

# 找 CCX 的位置，算「相邻 CCX 的间隔」
pos = [i for i,l in enumerate(lines) if l.startswith('CCX ')]
print(f'总操作 = {len(lines):,}, CCX = {len(pos):,}')
if len(pos) < 2:
    print('CCX 太少'); sys.exit()
gaps = [pos[i+1]-pos[i] for i in range(len(pos)-1)]
g = collections.Counter(min(x,50) for x in gaps)
print()
print('相邻 CCX 的间隔分布（<=10 归到各自，>10 归到 50）:')
for k in sorted(g):
    bar = '#' * min(50, g[k]// max(1,len(gaps)//2000))
    print(f'  间隔 {k:>3}: {g[k]:>7,} 次  {bar}')
print()
print(f'间隔 = 1（严格连续）: {g.get(1,0):,} 次 ({g.get(1,0)/len(gaps)*100:.1f}%)')
print(f'间隔 <= 5:            {sum(v for k,v in g.items() if k<=5):,} ({sum(v for k,v in g.items() if k<=5)/len(gaps)*100:.1f}%)')
print(f'间隔 <= 20:           {sum(v for k,v in g.items() if k<=20):,} ({sum(v for k,v in g.items() if k<=20)/len(gaps)*100:.1f}%)')
print(f'最大间隔: {max(gaps):,}')
print()
# 找「最长的近似连续段」（间隔<=gap_tol 视为一段）
for tol in (1, 3, 5, 10):
    runs = []; cur = 1
    for x in gaps:
        if x <= tol: cur += 1
        else: runs.append(cur); cur = 1
    runs.append(cur)
    runs.sort(reverse=True)
    print(f'容差 {tol:>2}: 段数={len(runs):,}, 最长={runs[0]}, 前5={runs[:5]}, 长度>=45 的段数={sum(1 for r in runs if r>=45)}')
