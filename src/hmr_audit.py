"""流式审计：每个 HMR 之后是否跟着作用在该经典位上的条件门。内存 O(未配对)。"""
import sys, re
HMR   = re.compile(r'^\s*HMR\s+q(\d+)\s+b(\d+)')
COND  = re.compile(r'^\s*\w+\s+.*?\bif\s+b(\d+)')
pending, ok, kinds = {}, 0, {}
for ln, line in enumerate(open(sys.argv[1], errors='replace'), 1):
    m = HMR.match(line)
    if m:
        pending[int(m.group(2))] = (ln, int(m.group(1))); continue
    m = COND.match(line)
    if m and int(m.group(1)) in pending:
        op = line.split()[0]; kinds[op] = kinds.get(op, 0) + 1
        del pending[int(m.group(1))]; ok += 1
print(f'{sys.argv[1].split("/")[-1]}: 配对 {ok} / 未配对 {len(pending)}   前馈门类型 {kinds}')
for b, (ln, q) in list(pending.items())[:5]:
    print(f'  行{ln}: HMR q{q} -> b{b} 之后无条件门')
