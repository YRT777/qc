"""invsqrt rewrite 搜索器：找「可抵消 / 可合并」的 CCX/CSWAP 模式。

搜索 3 类模式（都是「语义等价，省 T」）：
  P1: 相邻「同一个 CCX」→ 抵消（省 2 CCX）
  P2: 相邻「同一个 CSWAP」→ 抵消（省 2 CSWAP）
  P3: 两个 CCX「共享 target 且 control 相同」→ 抵消

输出：找到的候选（行号 + 模式 + 省多少 T）

用法：
  python rewrite_search.py <invsqrt.kmx>
"""
import re
import sys
from pathlib import Path

QRE = re.compile(r'q(\d+)')


def qs(line):
    return tuple(int(x) for x in QRE.findall(line))


def load(path):
    return [l.rstrip('\n') for l in open(path, encoding='utf-8', errors='replace') if l.strip()]


def find_cancellations(lines):
    """找相邻重复的 CCX / CSWAP / CX（两两抵消）。"""
    hits = []
    i = 0
    while i + 1 < len(lines):
        a, b = lines[i], lines[i + 1]
        if a == b and a.split(' ')[0] in ('CCX', 'CSWAP', 'CX', 'CZ'):
            hits.append({'i': i, 'kind': 'adjacent_same', 'op': a, 'save_T': 2 if a.startswith(('CCX', 'CSWAP')) else 0})
            i += 2
        else:
            i += 1
    return hits


def find_swap_pairs(lines):
    """找「A B A B」形式的 4-窗口（两个门各出现两次 → 全抵消）。"""
    hits = []
    for i in range(len(lines) - 3):
        w = lines[i:i + 4]
        if w[0] == w[2] and w[1] == w[3] and w[0] != w[1]:
            if w[0].split(' ')[0] in ('CCX', 'CSWAP') and w[1].split(' ')[0] in ('CCX', 'CSWAP'):
                hits.append({'i': i, 'kind': 'abab', 'ops': w, 'save_T': 4})
    return hits


def find_commute_cancel(lines):
    """找「A B A」且 A、B 幺正可交换（共享 target 或 control 不冲突）→ A A 抵消，B 保留。"""
    hits = []
    for i in range(len(lines) - 2):
        a, b, c = lines[i], lines[i + 1], lines[i + 2]
        if a != c:
            continue
        op = a.split(' ')[0]
        if op not in ('CCX', 'CSWAP'):
            continue
        qa, qb = qs(a), qs(b)
        # 简单条件：b 的 target 不在 a 的 control/target 里（即 b 不碰 a 的 wire）
        if set(qb) & set(qa):
            continue
        hits.append({'i': i, 'kind': 'ABA_commute', 'ops': [a, b, c], 'save_T': 2})
    return hits


def main():
    path = Path(sys.argv[1])
    lines = load(path)
    print(f'{path.name}: {len(lines):,} 行')

    ops = {}
    for l in lines:
        k = l.split(' ')[0]
        ops[k] = ops.get(k, 0) + 1
    print('op 分布:', dict(sorted(ops.items(), key=lambda x: -x[1])[:6]))
    print()

    for name, fn in [('P1 相邻同门抵消', find_cancellations),
                     ('P2 ABAB 四窗口', find_swap_pairs),
                     ('P3 ABA 可交换抵消', find_commute_cancel)]:
        hits = fn(lines)
        save = sum(h['save_T'] for h in hits)
        print(f'=== {name}: {len(hits)} 个，可省 {save} T ===')
        for h in hits[:5]:
            print(f'  L{h["i"]:,}: {h.get("op") or h.get("ops")}')
        if len(hits) > 5:
            print(f'  ...（共 {len(hits)} 个）')
        print()


if __name__ == '__main__':
    main()
