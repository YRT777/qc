"""invsqrt 位并行模拟：因为 X 基状态始终是基态（无 H 门），可把每个 qubit 表示成
「每个样本 x 上的 bool 数组」，一次算 4096 个 x。

输出：每个 Z_POW 处 q21 的取值（= 该旋转的角度是否生效）。
"""
import re
import numpy as np

PATH = '/tmp/inv1550.kmx'
S = 4096                      # 样本数
rng = np.random.default_rng(0)
XS = rng.integers(1, 3_133_452, size=S)
XS[0] = 159

ops = []
for l in open(PATH, encoding='utf-8'):
    s = l.strip()
    if not s or s.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
        continue
    ops.append(s)

W = 46
v = [np.zeros(S, dtype=bool) for _ in range(W)]
for b in range(22):
    v[b] = ((XS >> b) & 1).astype(bool)
CB = {}                       # 经典比特 → bool 数组
ZERO = np.zeros(S, dtype=bool)
ONES = np.ones(S, dtype=bool)

QRE = re.compile(r'q(\d+)')
BRE = re.compile(r'b(\d+)')

phase = np.zeros(S, dtype=np.float64)
stack = []
records = []                  # (op index, angle, q21 的取值)
nHMR = 0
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
        v[qs[2]] = v[qs[2]] ^ (v[qs[0]] & v[qs[1]] & cond)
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
        nHMR += 1
    elif op == 'R' and qs:
        v[qs[0]] = ZERO.copy()
    elif op == 'BIT_INVERT' and bs:
        cur = CB.get(bs[0], ZERO)
        CB[bs[0]] = cur ^ True
    elif op == 'BIT_STORE0' and bs:
        CB[bs[0]] = ZERO.copy()
    elif op == 'Z' and qs:
        phase += 0.5 * v[qs[0]].astype(np.float64)
    elif op == 'CZ' and len(qs) >= 2:
        phase += 0.5 * (v[qs[0]] & v[qs[1]]).astype(np.float64)
    elif op == 'CCZ' and len(qs) >= 3:
        phase += 0.5 * (v[qs[0]] & v[qs[1]] & v[qs[2]]).astype(np.float64)
    elif op == 'NEG':
        phase += 0.5 * cond.astype(np.float64)
    elif op == 'Z_POW' and qs:
        ang = float(t[-1])
        phase += ang * v[qs[0]].astype(np.float64)
        records.append((i, ang, v[qs[0]].copy()))

print(f'ops={len(ops):,}  HMR={nHMR}  Z_POW 记录 {len(records)} 个')
print(f'\n{"op":>6}{"angle":>14}{"q21=1 的比例":>14}')
for i, ang, bits in records:
    print(f'{i:>6}{ang:>14.8f}{bits.mean():>14.3f}')

tot = phase % 1.0
import math as _m
fr = np.array([1.0/_m.sqrt(int(x)) for x in XS]); fr = fr - np.floor(fr)
print(f'\n总相位（mod 1）: min={tot.min():.6f} max={tot.max():.6f} 中位={np.median(tot):.6f}')
print(f'frac(1/√x)     : min={fr.min():.6f} max={fr.max():.6f} 中位={np.median(fr):.6f}')
for nm, cand in (('frac(1/√x)', fr), ('1-frac', 1-fr), ('2*frac', (2*fr) % 1), ('-frac', (-fr) % 1)):
    diff = (tot - cand + 0.5) % 1 - 0.5
    print(f'  vs {nm:<12} 平均|差|={np.abs(diff).mean():.6f} 最大={np.abs(diff).max():.6f}')

# 保存 q21 的 8 个真 rotation（跳过 Clifford 0.5/1.5）
real = [(i, ang, bits) for i, ang, bits in records if 0 < ang < 0.49]
np.savez('/tmp/inv_q21.npz',
         xs=XS,
         **{f'op{i}': bits for i, ang, bits in real})
print(f'\n已保存 {len(real)} 个真 rotation 的 q21 位向量到 /tmp/inv_q21.npz')

# 对照：frac(1/sqrt(x)) 的二进制位
import math
frac = np.array([1.0 / math.sqrt(int(x)) for x in XS])
fr = frac - np.floor(frac)
print(f'\n对照 1/√x：')
print(f'{"op":>6}{"angle":>12}  {"与 frac(1/√x) 的 bit 相关":>28}')
for i, ang, bits in real:
    # 找和哪个 bit 最相关
    best = None
    for bpos in range(0, 24):
        cand = ((np.floor(fr * (2 ** (bpos + 1))).astype(np.int64) & 1) == 1)
        agree = (cand == bits).mean()
        if best is None or agree > best[1]:
            best = (bpos, agree)
    print(f'{i:>6}{ang:>12.6f}  最大一致率 {best[1]*100:5.1f}%（frac bit {best[0]}）')
