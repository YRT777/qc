"""原版 dqi（塔式算术）的常驻工作区有多大？与我们的移植版对比。

方法：build() 后读 builder.wire_log 的 alloc/free 事件，算每根 qubit 的生命期，
再看峰值时刻有多少根是「常驻」（峰值前分配、峰值后释放）。
"""
import sys
import collections

ROOT = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo'
TASK = ROOT + '/tasks/dqi-reed-solomon/circuits/discovered'
sys.path.insert(0, TASK)
sys.path.insert(0, ROOT)

import circuit as C

b, tof = C.build()
print(f'原版：Toffoli = {tof:,}  peak_qubits = {b.peak_qubits}')

log = b.wire_log
print(f'wire_log 事件 {len(log):,} 条')

alloc = {}
free = {}
for ev in log:
    kind = ev[0]
    if kind == 'alloc':
        q, pos = ev[1], ev[2]
        alloc.setdefault(q, pos)
    elif kind == 'free':
        q, pos = ev[1], ev[2]
        free[q] = pos

print(f'alloc 过的 qubit {len(alloc)} 根，free 过 {len(free)} 根')

# 生命期（按 pos 排序；pos 可能是 token，先看类型）
sample = next(iter(alloc.values()))
print(f'pos token 类型: {type(sample)}  样例 {sample!r}')

# 用事件索引当序
order = {}
for i, ev in enumerate(log):
    if ev[0] == 'alloc':
        order.setdefault(ev[1], i)
    elif ev[0] == 'free':
        order[ev[1]] = order.get(ev[1], i)

life = {}
for q in alloc:
    a = order.get(q, 0)
    f = free.get(q)
    fi = None
    for i, ev in enumerate(log):
        if ev[0] == 'free' and ev[1] == q:
            fi = i
            break
    life[q] = (a, fi)

never = [q for q, (a, f) in life.items() if f is None]
print(f'从未释放（常驻到结尾）的 qubit = {len(never)} 根')

# 生命期长度分布
import numpy as np
lens = np.array([(f if f is not None else len(log)) - a for q, (a, f) in life.items()])
print(f'\n生命期长度: 中位 {int(np.median(lens)):,}  最长 {lens.max():,}  最短 {lens.min():,}  （总事件 {len(log):,}）')
for thr in (0.9, 0.5, 0.1):
    print(f'  生命期 > {thr*100:.0f}% 全程的 qubit: {int((lens > thr*len(log)).sum())} 根')
