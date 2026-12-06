"""按正确语义算 wire 生命周期：CX/CCX 的每个参数位都是「读+写」，只有 HMR/X 才是写。

输出：每个 wire 的 [首读, 末写] 区间，以及扫描线的峰值重叠。
"""
import sys, re
path = sys.argv[1] if len(sys.argv) > 1 else '/tmp/iv36.kmx'
lines = [l for l in open(path).read().splitlines()
         if l and not l.startswith(('APPEND_TO_REGISTER','REGISTER'))]

first, last = {}, {}
nq = 0
for i, l in enumerate(lines):
    t = l.split()
    qs = [int(x[1:]) for x in t[1:] if re.fullmatch(r'q\d+', x)]
    for q in qs:
        nq = max(nq, q+1)
        if q not in first: first[q] = i
        last[q] = i

# 扫描线：每个 op 处活跃 = first<=i<=last 的 wire 数
diff = [0]*(len(lines)+2)
for q in first:
    diff[first[q]] += 1
    diff[last[q]+1] -= 1
cur = peak = 0; peak_at = 0
for i in range(len(lines)):
    cur += diff[i]
    if cur > peak: peak, peak_at = cur, i

print(f'declared Q = {nq}')
print(f'峰值重叠 = {peak}（在 op {peak_at}）')
print(f'差值 = {nq - peak}')
# 生命周期最短的几根
spans = sorted(((last[q]-first[q], q, first[q], last[q]) for q in first))[:6]
print('最短的六根:', [(q, a, b) for _, q, a, b in spans])
