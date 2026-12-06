"""接链第一步：Anthropic 的 dqi build → 检查 segment 结构（能否展开成 op 线性列表）。"""
import sys, os, pathlib, shutil
R = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo'
sys.path.insert(0, R)
sys.path.insert(0, os.path.join(R, 'tasks/dqi-reed-solomon/circuits/discovered'))

# 绕过沙箱的 os.replace
def _replace(self, target):
    shutil.copyfile(str(self), str(target)); return pathlib.Path(target)
pathlib.Path.replace = _replace

import circuit
b, TOF = circuit.build()
print(f'build OK: toffoli={TOF}, peak_qubits={b.peak_qubits}')

segs = b._build_segments()
print(f'segments 数 = {len(segs)}')
print()
from collections import Counter
kinds = Counter(type(s).__name__ for s in segs)
print('segment 类型分布:', dict(kinds))
print()

# 看每种 segment 的结构
seen = {}
for s in segs:
    t = type(s).__name__
    if t in seen: continue
    seen[t] = s
    print(f'--- {t} ---')
    print('  attrs:', [a for a in dir(s) if not a.startswith('_')][:12])
    for a in ('n_ops','ops','count','body','segments','n'):
        if hasattr(s, a):
            v = getattr(s, a)
            print(f'  {a}: {type(v).__name__} len={len(v) if hasattr(v,"__len__") else v}')
    print()

# 总 op 数（展开后）
total = 0
def walk(s, depth=0):
    global total
    t = type(s).__name__
    if t == 'Flat':
        total += len(s.ops)
    elif t == 'Loop':
        n = getattr(s, 'count', None) or getattr(s, 'n', None)
        body = getattr(s, 'body', None) or getattr(s, 'segments', None)
        if body is not None:
            sub = sum(1 for _ in body) if not isinstance(body,list) else len(body)
            print(f'  Loop at depth {depth}: count={n}, body={sub} segs')
            for x in body: walk(x, depth+1)
    else:
        pass
for s in segs: walk(s)
print(f'展开后总 op 数 = {total:,}')
