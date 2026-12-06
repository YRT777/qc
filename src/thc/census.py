"""Census：扫电路，找「Toffoli 级联段」——可被「条件干净模板」替换的候选。

manwithacat 的做法（HW-09）：
  - 12 输入 AND：36 Toffoli 的级联 → 19 static（18 expected）
  - 6 输入 AND：14 Toffoli 的级联 → 8 static（7.5 expected）
识别特征：
  - 一段连续的 CCX（中间少穿插非 CCX）
  - 长度约 36 或 14
  - 目标是「单个 flag bit」（所有 CCX 打同一个目标，或少数几个）
"""
import sys
from pathlib import Path
import collections

KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km
import io


def load_kmx_lines(path):
    c = km.Circuit.from_file(open(path, 'rb'), format='kmb')
    buf = io.StringIO(); c.to_file(buf, format='kmx')
    return [l.strip() for l in buf.getvalue().split('\n')
            if l.strip() and not l.startswith(('REGISTER', 'APPEND'))]


def find_ccx_runs(lines, max_gap=6, min_len=8):
    """找连续的 CCX 段（中间非 CCX 不超过 max_gap 行）。"""
    pos = [i for i, l in enumerate(lines) if l.startswith('CCX ')]
    if not pos: return []
    runs = []; cur = [pos[0]]
    for p in pos[1:]:
        if p - cur[-1] <= max_gap: cur.append(p)
        else: runs.append(cur); cur = [p]
    runs.append(cur)
    return [r for r in runs if len(r) >= min_len]


def census(path, verbose=True):
    lines = load_kmx_lines(path)
    runs = find_ccx_runs(lines)
    print(f'{path.split("/")[-1]}: 总 ops {len(lines):,}，CCX 段（≥8）{len(runs)} 个')
    # 按长度分类
    sizes = collections.Counter(len(r) for r in runs)
    print('  段长度分布（top 12）:')
    for k, v in sorted(sizes.items(), key=lambda x: -x[1])[:12]:
        print(f'    长度 {k:3d}: {v:4d} 段')
    # 目标比特分布（每段）
    print()
    print('  前 8 段的细节:')
    for r in runs[:8]:
        targets = collections.Counter(lines[p].split()[3] for p in r)
        top = targets.most_common(3)
        print(f'    ops {r[0]:>10}..{r[-1]:<10} 长 {len(r):3d}  '
              f'目标 top3: {top}')
    return runs, lines


if __name__ == '__main__':
    P = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_1102/busya_out/dqi.kmb'
    census(P)
