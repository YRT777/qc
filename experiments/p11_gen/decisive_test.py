"""决定性判定：op 14000-26000 的 CCX 控制对，是「偏移位×偏移位」(δ²/δ·δ) 还是「偏移位×内部wire」(乘常数)？"""
import collections, re
lines = open('v22.kmx', encoding='utf-8').read().split('\n')
ops = []
for l in lines:
    t = l.split()
    if t: ops.append((t[0], [int(x[1:]) for x in t[1:] if x.startswith('q')]))
OFF = set(range(0, 14))      # q0-q13 = 14 位偏移（docs/235）
ADDR = set(range(14, 22))    # q14-q21 = 8 位地址
ccx = [(i, w) for i, (o, w) in enumerate(ops) if o == 'CCX' and len(w) == 3 and 14000 <= i < 26000]
print(f"op 14000-26000: CCX = {len(ccx)}")

cat = collections.Counter()
detail = collections.defaultdict(list)
for i, w in ccx:
    a, b, t = w
    if a in OFF and b in OFF: k = 'δ×δ（偏移位×偏移位）'
    elif (a in OFF and b in ADDR) or (a in ADDR and b in OFF): k = 'δ×地址'
    elif a in ADDR and b in ADDR: k = '地址×地址'
    elif (a in OFF and b > 21) or (b in OFF and a > 21): k = 'δ×内部wire（乘常数）'
    elif a > 21 and b > 21: k = '内部×内部'
    else: k = '其它'
    cat[k] += 1; detail[k].append((i, w))

print(f"\n{'类别':<24} {'CCX':>5} {'占比':>7}")
for k, n in cat.most_common():
    print(f"  {k:<22} {n:>5} {n/len(ccx)*100:>6.1f}%")
print()
for k in detail:
    print(f"--- {k} 前 5 个：")
    for i, w in detail[k][:5]:
        print(f"    op {i:>5}: CCX {w}")
