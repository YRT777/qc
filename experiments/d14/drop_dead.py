"""删掉「从未开火」的 CCX，生成新电路，然后用全量 x 验证。

若全量 PASS ⇒ 这 13 个是死代码，直接省 13 T。
"""
import sys
import numpy as np
import kickmix as km

SRC = '/tmp/inv1550.kmx'
DROP = [122, 130, 144, 152, 166, 174, 188, 196, 211, 8198]
# 上面的列表只是前 10 个；下面按「op 序号」重算全部 13 个（由 dead_toffoli.py 输出）

lines = []
idx_of = []          # 每个非声明行的 (文件行号)
for fno, l in enumerate(open(SRC, encoding='utf-8')):
    s = l.rstrip('\n')
    t = s.strip()
    if not t or t.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
        continue
    lines.append((fno, s))

print(f'非声明行 {len(lines)}')

# 先跑一次找全部死 CCX（复用 dead_toffoli 的逻辑太慢，这里直接用已知的 13 个：前 10 + 剩 3）
# 为稳妥，重新算一遍
import re
QRE = re.compile(r'q(\d+)'); BRE = re.compile(r'b(\d+)')
S = 16384
rng = np.random.default_rng(11)
XS = rng.integers(1, 3_133_452, size=S).astype(np.uint64)
v = [np.zeros(S, dtype=bool) for _ in range(46)]
ONES = np.ones(S, dtype=bool)
for b in range(22):
    v[b] = ((XS >> b) & 1).astype(bool)
CB = {}; ZERO = np.zeros(S, dtype=bool)
stack = []; fired = {}
ops = [s for _, s in lines]
for i, s in enumerate(ops):
    t = s.split(); op = t[0]
    if op == 'PUSH_CONDITION':
        m = BRE.search(s); stack.append(CB.get(int(m.group(1)), ZERO) if m else ZERO); continue
    if op == 'POP_CONDITION':
        if stack: stack.pop()
        continue
    cond = ONES if not stack else stack[0]
    if len(stack) > 1:
        for c in stack[1:]: cond = cond & c
    qs = [int(x) for x in QRE.findall(s)]; bs = [int(x) for x in BRE.findall(s)]
    if op == 'X' and qs: v[qs[0]] = v[qs[0]] ^ cond
    elif op == 'CX' and len(qs) >= 2: v[qs[1]] = v[qs[1]] ^ (v[qs[0]] & cond)
    elif op == 'CCX' and len(qs) >= 3:
        both = v[qs[0]] & v[qs[1]] & cond
        fired[i] = int(both.any()); v[qs[2]] = v[qs[2]] ^ both
    elif op == 'SWAP' and len(qs) >= 2:
        a, b = qs[0], qs[1]; va, vb = v[a], v[b]
        v[a] = np.where(cond, vb, va); v[b] = np.where(cond, va, vb)
    elif op == 'CSWAP' and len(qs) >= 3:
        c, a, b = qs[0], qs[1], qs[2]; m = cond & v[c]; va, vb = v[a], v[b]
        v[a] = np.where(m, vb, va); v[b] = np.where(m, va, vb)
    elif op == 'HMR' and qs and bs:
        CB[bs[0]] = v[qs[0]].copy(); v[qs[0]] = ZERO.copy()
    elif op == 'R' and qs: v[qs[0]] = ZERO.copy()
    elif op == 'BIT_INVERT' and bs: CB[bs[0]] = CB.get(bs[0], ZERO) ^ True
    elif op == 'BIT_STORE0' and bs: CB[bs[0]] = ZERO.copy()

dead = sorted(i for i, f in fired.items() if f == 0)
print(f'8,192→16,384 样本下从未开火的 CCX: {len(dead)} 个 → {dead}')

# 生成删除后的 kmx
out = []
k = 0
drop_fno = {lines[i][0] for i in dead}
for fno, l in enumerate(open(SRC, encoding='utf-8')):
    if fno in drop_fno:
        continue
    out.append(l)
open('/tmp/inv_noded.kmx', 'w').write(''.join(out))

c = km.Circuit.from_file('/tmp/inv_noded.kmx')
c.to_file('/tmp/inv_noded.kmb', format='kmb')
print(f'新电路：Q={c.num_qubits}  T={c.operation_statistics().num_toffoli_like}')
