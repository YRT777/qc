"""Census v3（优化）：只在 CCX 密集处建依赖图，找 AND 站点。"""
import sys, re, collections
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src/thc')
from flow import load_lines
from depgraph import build_dep

if __name__ == '__main__':
    lines = load_lines('/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_1102/busya_out/dqi.kmb')
    N = len(lines)
    # 只扫 unextract（52M-64M），找 CCX 密集的锚点
    ccx_pos = [i for i in range(52_000_000, N, 1) if lines[i].startswith('CCX ')]
    print(f'unextract 段 CCX 数: {len(ccx_pos):,}')
    # 聚成簇（间隔 < 100）
    clusters = []
    cur = [ccx_pos[0]]
    for p in ccx_pos[1:]:
        if p - cur[-1] < 100: cur.append(p)
        else: clusters.append(cur); cur = [p]
    clusters.append(cur)
    # 只看「>= 8 个 CCX」的簇
    big = [c for c in clusters if len(c) >= 8]
    print(f'簇（>=8 CCX）: {len(big):,}')
    print()
    # 对前 20 个大簇建依赖图
    QRE = re.compile(r'\bq(\d+)\b')
    found = []
    for c in big[:20]:
        lo, hi = c[0] - 30, c[-1] + 30
        watch = set()
        for i in range(lo, hi):
            for m in QRE.findall(lines[i]): watch.add(int(m))
        dep = build_dep(lines, lo, hi, sorted(watch))
        for q, d in dep.items():
            k = len(d - {q})
            if k in (5, 11):
                found.append((lo, q, k, sorted(d - {q})))
    print(f'找到 {len(found)} 个「输入集 = 5 或 11」的候选:')
    for lo, q, k, inp in found[:10]:
        print(f'  @{lo} q{q}: {k} 输入 = {inp[:13]}')
