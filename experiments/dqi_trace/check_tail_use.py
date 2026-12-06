"""预登记检验：unsynthesis / unconvert 写的 wire，在之后是否仍被读取。

逻辑：如果一个 wire 在 unsynthesis（或 unconvert）区间内被写，且之后再也没有
任何 op 把它当「读」（控制位/输入）或「写」目标，那么这段撤销的唯一作用就是
把它复位到 |0> —— 那就可以整体换成 HMR（T 记账 0）。

门的读写口径（保守）：
  CX a b / CCX a b c / CCZ a b c   → 前面全是「读」，最后一个是「写」
  CSWAP a b c / SWAP a b           → 全部既读又写（保守）
  X / R / Z / Z_POW q / HMR q b    → 单个 wire：X/R/HMR 写，Z/Z_POW 读
  CZ a b                           → 都读
  其余                              → 全部按「读」处理（保守）

用法：python3 check_tail_use.py
"""
import os, re
from collections import defaultdict

KMX = 'experiments/dqi_trace/dqi.kmx'
TAGRE = re.compile(r'INFO_TAG\s+"([^"]+)"')
QRE = re.compile(r'^q(\d+)$')

READ_CTRL = {'CX', 'CCX', 'CCZ'}
BOTH = {'CSWAP', 'SWAP', 'CZ'}
WRITE1 = {'X', 'R', 'HMR', 'Z_POW', 'Z'}   # 单 wire 门，按写/读分别处理


def wires(tokens):
    out = []
    for t in tokens:
        m = QRE.match(t)
        if m:
            out.append(int(m.group(1)))
    return out


def main():
    size = os.path.getsize(KMX) / 1e9
    print(f'解析 {KMX}（{size:.2f} GB）...', flush=True)

    stack = []
    # 记录每个顶层阶段：起始行、结束行
    top_ranges = []           # [(name, start, end_exclusive)]
    cur_top = None
    cur_top_start = 0
    top_enters = []

    # 第一遍：只找顶层阶段的行区间
    with open(KMX, 'r', encoding='utf-8', errors='replace') as f:
        for i, line in enumerate(f):
            if line.startswith('INFO_TAG'):
                m = TAGRE.search(line)
                if not m:
                    continue
                nm = m.group(1)
                if nm.startswith('@enter:'):
                    if not stack:
                        cur_top = nm[7:]
                        cur_top_start = i
                    stack.append(nm[7:])
                else:
                    if stack:
                        stack.pop()
                    if not stack and cur_top is not None:
                        top_ranges.append((cur_top, cur_top_start, i))
                        cur_top = None
    print('顶层阶段顺序：')
    for nm, a, b in top_ranges:
        print(f'  {nm:20s} 行 {a:>12,} .. {b:>12,}')

    targets = {'unsynthesis', 'unconvert'}
    for nm, a, b in top_ranges:
        if nm not in targets:
            continue
        # 第二遍：只跑这一段，收集「被写」的 wire
        written = set()
        with open(KMX, 'r', encoding='utf-8', errors='replace') as f:
            for i, line in enumerate(f):
                if i < a:
                    continue
                if i >= b:
                    break
                sp = line.find(' ')
                op = line[:sp] if sp > 0 else line.strip()
                ws = wires(line[sp + 1:].split()) if sp > 0 else []
                if not ws:
                    continue
                if op in READ_CTRL and len(ws) >= 2:
                    written.add(ws[-1])
                elif op in BOTH:
                    written.update(ws)
                elif op in ('X', 'R', 'HMR'):
                    written.update(ws)
                elif op == 'Z_POW':
                    pass
        # 第三遍：这一段结束后，这些 wire 是否还被碰
        still = defaultdict(int)
        after_end = top_ranges[-1][2]
        with open(KMX, 'r', encoding='utf-8', errors='replace') as f:
            for i, line in enumerate(f):
                if i < b:
                    continue
                sp = line.find(' ')
                op = line[:sp] if sp > 0 else line.strip()
                ws = wires(line[sp + 1:].split()) if sp > 0 else []
                for w in ws:
                    if w in written:
                        still[(w, op)] += 1
        tot = sum(still.values())
        print(f'\n=== {nm} ===')
        print(f'  区间内被写的 wire 数：{len(written)}')
        print(f'  区间之后被碰的总次数：{tot:,}')
        if tot:
            byop = defaultdict(int)
            bywire = defaultdict(int)
            for (w, op), c in still.items():
                byop[op] += c
                bywire[w] += c
            print('  按门类型：', dict(sorted(byop.items(), key=lambda kv: -kv[1])[:10]))
            print('  top10 wire：', sorted(bywire.items(), key=lambda kv: -kv[1])[:10])


if __name__ == '__main__':
    main()
