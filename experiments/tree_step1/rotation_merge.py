"""invsqrt 的 rotation 合并分析。

原理：
- R 门 = Z 轴 rotation（对角）→ 和 CZ / Z / X? 对易性：
  - R 与 CZ：对易（CZ 是对角，R 是单比特对角）
  - R 与 Z：对易
  - R 与 CX：**不对易**（CX 把 Z_i 变成 Z_i Z_j）
  - R 与 CCX：不对易
  - R 与 HMR：不确定（HMR 是测量，会塌缩）→ 保守：视为障碍
  - R 与 R（同一 qubit）：可合并（角度相加）
  - R 与 R（不同 qubit）：对易

目标：对每个 qubit，找它的 R 门序列，检查「相邻两个 R 之间」是否只有对易门。
如果是 → 可合并，省 (k-1) 个 rotation。
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

QRE = re.compile(r'q(\d+)')

# 与「Z 轴 rotation」对易的门（保守列表）
COMMUTE = {'CZ', 'Z', 'R', 'X'}   # X 与 R 不对易！但 X 是翻转，会把 R 变成 R^-1
# 保守：只允许 CZ / Z 作为对易门
SAFE = {'CZ', 'Z'}


def qs(line):
    return tuple(int(x) for x in QRE.findall(line))


def main():
    path = Path(sys.argv[1])
    lines = [l.strip() for l in open(path, encoding='utf-8', errors='replace') if l.strip()]
    print(f'{path.name}: {len(lines):,} 行')

    # 收集每个 R 的位置和 qubit
    r_pos = []   # (line_idx, qubit)
    for i, l in enumerate(lines):
        if l.startswith('R '):
            q = qs(l)
            if q:
                r_pos.append((i, q[0]))
    print(f'R 门总数: {len(r_pos)}')

    # 每个 qubit 的 R
    by_q = defaultdict(list)
    for i, q in r_pos:
        by_q[q].append(i)

    # 对每个 qubit，检查相邻 R 之间是否只有 SAFE 门
    total_merge = 0
    detail = []
    for q, poses in sorted(by_q.items()):
        if len(poses) < 2:
            continue
        mergeable = 0
        for a, b in zip(poses, poses[1:]):
            between = lines[a + 1:b]
            # 只看「碰到 q」的门：如果门不碰 q，则不影响（对易）
            blocked = False
            for ln in between:
                if not ln:
                    continue
                touched = qs(ln)
                if q not in touched:
                    continue
                op = ln.split(' ')[0]
                if op not in SAFE:
                    blocked = True
                    break
            if not blocked:
                mergeable += 1
        if mergeable:
            total_merge += mergeable
            detail.append((q, len(poses), mergeable))

    print()
    print(f'=== 可合并的 R 对: {total_merge} 个（省 {total_merge} rotation）===')
    print(f'=== 预估收益: +{total_merge * 0.038:.3f} GM ===')
    print()
    print('=== 按 qubit 明细（前 15）===')
    for q, n, m in sorted(detail, key=lambda x: -x[2])[:15]:
        print(f'  q{q:>2}: {n} 个 R，{m} 对可合并')


if __name__ == '__main__':
    main()
