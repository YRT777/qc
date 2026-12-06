"""按 INFO_TAG 嵌套结构，把 Toffoli 归因到阶段（最内层 + 顶层）。"""
import re
import sys
from collections import Counter, defaultdict

TOF = {'CCX', 'CCZ', 'CSWAP'}


def analyze(path):
    stack = []
    inner = Counter()          # 最内层阶段
    top = Counter()            # 顶层阶段
    tot = 0
    with open(path, encoding='utf-8') as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            if s.startswith('INFO_TAG'):
                m = re.search(r'@(enter|exit):(\S+)', s)
                if m:
                    kind, name = m.group(1), m.group(2)
                    if kind == 'enter':
                        stack.append(name)
                    else:
                        if stack and stack[-1] == name:
                            stack.pop()
                continue
            op = s.split()[0]
            if op in TOF:
                tot += 1
                inner[stack[-1] if stack else '(root)'] += 1
                top[stack[0] if stack else '(root)'] += 1
    return tot, inner, top


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else '/tmp/official_ref.kmx'
    tot, inner, top = analyze(path)
    print(f'总 Toffoli {tot:,}\n')
    print('=== 顶层阶段 ===')
    for k, v in top.most_common():
        print(f'  {k:<28}{v:>10,}  {v/tot*100:>5.1f}%')
    print('\n=== 最内层阶段（前 16） ===')
    for k, v in inner.most_common(16):
        print(f'  {k:<28}{v:>10,}  {v/tot*100:>5.1f}%')
