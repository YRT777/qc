"""找「永远不开火」的 Toffoli。

自检：模拟结束后 x 必须被还原（这个能验证 X 基模拟是否正确）。
然后统计每个 CCX 在全部采样 x 上是否触发过。
"""
import re
import numpy as np

PATH = '/tmp/inv1550.kmx'
S = 8192
rng = np.random.default_rng(7)
XS = rng.integers(1, 3_133_452, size=S).astype(np.uint64)

ops = []
for l in open(PATH, encoding='utf-8'):
    s = l.strip()
    if not s or s.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
        continue
    ops.append(s)

W = 46
v = [np.zeros(S, dtype=bool) for _ in range(W)]
x0 = [v[b].copy() for b in range(22)]
for b in range(22):
    v[b] = ((XS >> b) & 1).astype(bool)
    x0[b] = v[b].copy()

CB = {}
ZERO = np.zeros(S, dtype=bool)
ONES = np.ones(S, dtype=bool)
QRE = re.compile(r'q(\d+)')
BRE = re.compile(r'b(\d+)')
stack = []
fired = {}
n = 0
for i, s in enumerate(ops):
    t = s.split()
    op = t[0]
    if op == 'PUSH_CONDITION':
        m = BRE.search(s)
        stack.append(CB.get(int(m.group(1)), ZERO) if m else ZERO)
        continue
    if op == 'POP_CONDITION':
        if stack:
            stack.pop()
        continue
    cond = ONES if not stack else stack[0]
    if len(stack) > 1:
        for c in stack[1:]:
            cond = cond & c
    qs = [int(x) for x in QRE.findall(s)]
    bs = [int(x) for x in BRE.findall(s)]

    if op == 'X' and qs:
        v[qs[0]] = v[qs[0]] ^ cond
    elif op == 'CX' and len(qs) >= 2:
        v[qs[1]] = v[qs[1]] ^ (v[qs[0]] & cond)
    elif op == 'CCX' and len(qs) >= 3:
        both = v[qs[0]] & v[qs[1]] & cond
        fired[i] = int(both.sum())
        v[qs[2]] = v[qs[2]] ^ both
    elif op == 'SWAP' and len(qs) >= 2:
        a, b = qs[0], qs[1]
        va, vb = v[a], v[b]
        v[a] = np.where(cond, vb, va)
        v[b] = np.where(cond, va, vb)
    elif op == 'CSWAP' and len(qs) >= 3:
        c, a, b = qs[0], qs[1], qs[2]
        m = cond & v[c]
        va, vb = v[a], v[b]
        v[a] = np.where(m, vb, va)
        v[b] = np.where(m, va, vb)
    elif op == 'HMR' and qs and bs:
        CB[bs[0]] = v[qs[0]].copy()
        v[qs[0]] = ZERO.copy()
    elif op == 'R' and qs:
        v[qs[0]] = ZERO.copy()
    elif op == 'BIT_INVERT' and bs:
        CB[bs[0]] = CB.get(bs[0], ZERO) ^ True
    elif op == 'BIT_STORE0' and bs:
        CB[bs[0]] = ZERO.copy()
    n += 1

ok = all(np.array_equal(v[b], x0[b]) for b in range(22))
print(f'自检：末态 x 全部还原 = {ok}   （False 说明模拟器有 bug）')
print(f'CCX 总数 {len(fired)}')

import collections
cnt = collections.Counter()
for f in fired.values():
    if f == 0: cnt['0'] += 1
    elif f < S*1e-3: cnt['<0.1%'] += 1
    elif f < S*0.01: cnt['0.1-1%'] += 1
    elif f < S*0.1: cnt['1-10%'] += 1
    elif f < S*0.4: cnt['10-40%'] += 1
    elif f <= S*0.6: cnt['40-60%'] += 1
    else: cnt['>60%'] += 1
print(f'\n开火率分布（{S} 个样本）：')
for k in ('0','<0.1%','0.1-1%','1-10%','10-40%','40-60%','>60%'):
    print(f'  {k:>8}: {cnt.get(k,0)}')
never = [i for i, f in fired.items() if f == 0]
print(f'\n从未开火的 CCX = {len(never)}')
if never:
    print('前 10 个：')
    for i in never[:10]:
        print(f'  op {i}: {ops[i][:56]}')
