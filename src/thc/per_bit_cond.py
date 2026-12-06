"""逐比特分析：每个 scratch 自己的恢复条件。"""
import sys, itertools, re, numpy as np
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src/thc')
from flow import load_lines, sim_segment

SITE = 56241351

def collect(site):
    lines = load_lines('/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_1102/busya_out/dqi.kmb')
    QRE = re.compile(r'\bq(\d+)\b')
    watch = set()
    for i in range(site, site+40):
        for m in QRE.findall(lines[i]): watch.add(int(m))
    watch = sorted(watch); n = len(watch)
    rows = []
    for bits in itertools.product([0,1], repeat=n):
        init = {q:b for q,b in zip(watch,bits)}
        out = sim_segment(lines, site, site+40, watch, init)
        rows.append((bits, init, out))
    return watch, rows

def cond_linear(rows, q, idx):
    """找 q 恢复的「线性必要条件」：对每个其他比特，看 q 是否与它相关"""
    oks = [b for b, init, out in rows if out[q]==init[q]]
    if not oks: return []
    out = []
    n = len(oks[0])
    for j in range(n):
        vals = set(b[j] for b in oks)
        if len(vals)==1:
            out.append((j, vals.pop()))
    return out

if __name__ == '__main__':
    watch, rows = collect(SITE)
    idx = {q:i for i,q in enumerate(watch)}
    n = len(watch)
    print(f'站点 @{SITE}: {n} 比特, {len(rows)} 样本')
    print()
    scratch = [787, 789, 791, 854, 866, 886]
    for q in scratch:
        oks = [b for b, init, out in rows if out[q]==init[q]]
        rate = len(oks)/len(rows)*100
        fixed = cond_linear(rows, q, idx)
        print(f'q{q}: 恢复 {len(oks)}/{len(rows)}（{rate:.1f}%）')
        if fixed:
            print('  单比特必要条件: ' + ', '.join(f'q{watch[j]}={v}' for j,v in fixed))
        else:
            print('  （无单比特条件 → 条件是多比特组合）')
