"""Liveness：每个比特的活跃区间 + 空闲窗口。

用途（manwithacat 的 census 依赖它）：
  - 判断一段 CCX 链「借用了哪条线」（该线在该区间外活跃、区间内被写）
  - 判断「哪些线在该区间内是干净的」（可借作 ancilla）

输出：
  - per-bit: first, last, [所有出现位置]
  - 给定区间 (lo, hi)，返回「区间内完全不活跃的比特」（干净线）
"""
import sys, io, re, collections
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

QRE = re.compile(r'\bq(\d+)\b')

def load_lines(path):
    c = km.Circuit.from_file(open(path, 'rb'), format='kmb')
    buf = io.StringIO(); c.to_file(buf, format='kmx')
    return [l.strip() for l in buf.getvalue().split('\n')
            if l.strip() and not l.startswith(('REGISTER', 'APPEND'))], c

def build_liveness(path):
    lines, circ = load_lines(path)
    occ = collections.defaultdict(list)
    for i, l in enumerate(lines):
        for m in QRE.findall(l):
            occ[int(m)].append(i)
    live = {q: (v[0], v[-1], len(v)) for q, v in occ.items()}
    return lines, occ, live, circ

def clean_in_span(occ, lo, hi):
    """返回在 [lo, hi] 内完全不活跃的比特（含从未出现过？不，只含出现过的）"""
    out = []
    for q, pos in occ.items():
        # 二分找 [lo, hi] 内是否有出现
        import bisect
        i = bisect.bisect_left(pos, lo)
        if i >= len(pos) or pos[i] > hi:
            out.append(q)
    return out

def active_in_span(occ, lo, hi):
    import bisect
    out = []
    for q, pos in occ.items():
        i = bisect.bisect_left(pos, lo)
        if i < len(pos) and pos[i] <= hi:
            out.append(q)
    return out

if __name__ == '__main__':
    P = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_1102/busya_out/dqi.kmb'
    lines, occ, live, circ = build_liveness(P)
    N = len(lines)
    print(f'{P.split("/")[-1]}: {N:,} ops, {len(occ)} 个比特出现过, Q={circ.num_qubits}')
    print()
    # 全局统计：每个比特的活跃跨度
    spans = sorted(((b-a, q, a, b, n) for q, (a, b, n) in live.items()), reverse=True)
    print('活跃跨度最大的 5 个比特:')
    for d, q, a, b, n in spans[:5]:
        print(f'  q{q}: {a:,}..{b:,}（跨度 {d:,} = {d/N*100:.1f}%），出现 {n} 次')
    print()
    print('活跃跨度最小的 5 个比特:')
    for d, q, a, b, n in spans[-5:]:
        print(f'  q{q}: {a:,}..{b:,}（跨度 {d:,} = {d/N*100:.2f}%），出现 {n} 次')
    print()
    # 关键：在一段「CCX 密集区」里，有多少比特是干净的
    for lo, hi, name in [(2_640_000, 2_660_000, 'extract 开头'),
                          (19_000_000, 19_020_000, 'scan 中段'),
                          (52_000_000, 52_020_000, 'unextract 开头')]:
        clean = clean_in_span(occ, lo, hi)
        act = active_in_span(occ, lo, hi)
        print(f'区间 [{lo:,}, {hi:,}]（{name}）: 活跃 {len(act)} 个，干净 {len(clean)} 个')
        if clean:
            print(f'  干净的前 12 个: {clean[:12]}')
