"""把 gf12_mul 的电路导成 kmx 文本，供审计与验证器使用。"""
import importlib.util
import sys

PATH = 'experiments/tree_step1/gf12_mul.py'
spec = importlib.util.spec_from_file_location('g', PATH)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

b = m.Builder(36)
aw, bw, ow = list(range(12)), list(range(12, 24)), list(range(24, 36))
m.mul12_into(b, aw, bw, ow)

lines = []
for op in b.ops:
    if op[0] == 'CCX':
        lines.append('CCX q%d q%d q%d' % (op[1], op[2], op[3]))
    elif op[0] == 'CX':
        lines.append('CX q%d q%d' % (op[1], op[2]))
    elif op[0] == 'CZIF':
        lines.append('CZ q%d q%d if b%d' % (op[1], op[2], op[3]))
    else:
        lines.append('HMR q%d b%d' % (op[1], op[2]))

out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/gf12_fixed.txt'
open(out, 'w').write('\n'.join(lines) + '\n')
ccx = sum(1 for l in lines if l.startswith('CCX'))
cz = sum(1 for l in lines if l.startswith('CZ'))
hmr = sum(1 for l in lines if l.startswith('HMR'))
print('行数 %d  CCX %d  CZ %d  HMR %d  峰值wire %d' % (len(lines), ccx, cz, hmr, b.peak))
