"""用 kickmix 自己读每个 Z_POW 处的 q21 值与增量相位（前缀截断法）。

做法：把 kmx 的 header + 前 p 条 op 写成临时文件，加载后模拟，读 q21 与 phase。
"""
import sys, tempfile, os, math
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/verifiers/invsqrt')
import numpy as np
import kickmix as km

PATH = '/tmp/inv1550.kmx'
header, ops = [], []
for l in open(PATH, encoding='utf-8'):
    s = l.rstrip('\n')
    t = s.strip()
    if not t:
        continue
    if t.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
        if not ops:
            header.append(s)
        continue
    ops.append(s)

print(f'header {len(header)} 行，ops {len(ops):,} 条')

XS = [1, 2, 3, 159, 1000, 1234567]
S = len(XS)

zpow = [i for i, s in enumerate(ops) if s.strip().startswith('Z_POW')]
real = [(i, float(ops[i].split()[-1])) for i in zpow if 1e-4 < float(ops[i].split()[-1]) < 0.49]
print(f'Z_POW {len(zpow)} 个，真 rotation {len(real)} 个')

c0 = km.Circuit.from_file('/Users/yurentao/Documents/分析/kaggle/QC/submissions/v30/invsqrt.kmb')
x_reg = list(c0.register_data['x'])
bits = ((np.array(XS, dtype=np.uint64)[None, :] >>
         np.arange(len(x_reg), dtype=np.uint64)[:, None]) & 1) == 1

fd, tmp = tempfile.mkstemp(suffix='.kmx')
os.close(fd)
prev_phase = None
rows = []
for p, ang in real:
    with open(tmp, 'w') as f:
        f.write('\n'.join(header + ops[:p]) + '\n')
    try:
        c = km.Circuit.from_file(tmp)
        sim = km.Simulator(batch_size=S, debug_print=False, counting_operations=False, seed=0)
        sim.clear_for_shot()
        sim.write_across_shots(x_reg, bits)
        sim.do(c)
        ph = [float(sim.read_shot_phase(i)) / 2 for i in range(S)]
        q21 = sim.read_across_shots(c.register_data['selection'] if 'selection' in c.register_data else x_reg)
    except Exception as e:
        rows.append((p, ang, None, None, str(e)[:60]))
        continue
    rows.append((p, ang, ph, None, None))

os.unlink(tmp)
print(f'\n{"op":>6}{"angle":>11}   ' + ''.join(f'{"x="+str(x):>15}' for x in XS))
for p, ang, ph, _, err in rows:
    if ph is None:
        print(f'{p:>6}{ang:>11.6f}   ERR {err}')
        continue
    inc = '' if prev_phase is None else ''
    print(f'{p:>6}{ang:>11.6f}   ' + ''.join(f'{v:>15.9f}' for v in ph))
    prev_phase = ph
