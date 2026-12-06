"""流式审计：HMR 之后是否跟着修正门，且区分「该补」和「不必补」。

规则：
  - 某根线最后一次被写的若是 CCX，测它会产生相位反冲 => 必须紧跟 if b 修正
  - 最后一次被写的若是 CX/X（不产生反冲），测量只为清零 => 不必补
内存 O(未配对)，58M 行也不进内存。
"""
import re
import sys

HMR = re.compile(r'^\s*HMR\s+q(\d+)\s+b(\d+)')
GATE = re.compile(r'^\s*([A-Z_]+)\s+(.*)$')
QIDS = re.compile(r'q(\d+)')
IFBIT = re.compile(r'\bif\s+b(\d+)')

last_writer = {}      # qid -> 'CCX' / 'CX' / 'X'
pending = {}          # bit -> (line, qid, need_fix)
ok = miss = free = 0

with open(sys.argv[1], errors='replace') as f:
    for ln, line in enumerate(f, 1):
        m = HMR.match(line)
        if m:
            q, bit = int(m.group(1)), int(m.group(2))
            nf = last_writer.get(q) == 'CCX'
            pending[bit] = (ln, q, nf)
            continue
        m = IFBIT.search(line)
        if m and int(m.group(1)) in pending:
            _, _, nf = pending.pop(int(m.group(1)))
            if nf:
                ok += 1
            continue
        g = GATE.match(line)
        if g:
            op = g.group(1)
            ids = QIDS.findall(g.group(2))
            if ids:
                last_writer[int(ids[-1])] = op

for bit, (ln, q, nf) in pending.items():
    if nf:
        miss += 1
    else:
        free += 1

name = sys.argv[1].split('/')[-1]
print('%s: 该补且补了 %d   该补没补 %d   不必补 %d' % (name, ok, miss, free))
