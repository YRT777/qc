"""12 个站点的完整条件分析（batch_size 优化）。

对每个站点：
  1) 用 batch 仿真 2048 种初值（一次跑完）
  2) 算每个 scratch 的恢复率
  3) 找 100% 干净线（可做 ancilla）
"""
import sys, re, itertools, numpy as np
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src/thc')
from flow import load_lines

KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

SITES = [56241351, 56983639, 57697854, 58375050, 59014682, 59616983,
         60181990, 60710030, 61200622, 61654205, 62071117, 62451279]
QRE = re.compile(r'\bq(\d+)\b')

def analyze_site(lines, site):
    watch = set()
    for i in range(site, site+40):
        for m in QRE.findall(lines[i]): watch.add(int(m))
    watch = sorted(watch); n = len(watch)
    seg = '\n'.join(lines[site:site+40])
    c = km.Circuit(seg)
    # 全 batch：2^n 个样本
    B = 1 << n
    sim = km.Simulator(batch_size=B, debug_print=False, seed=1)
    sim.use_same_registers_as(c)
    # 写初值（每个样本的每个比特）
    mask = km.array([km.q(q) for q in watch])
    vals = np.zeros((len(watch), B), dtype=bool)
    for b in range(B):
        for j in range(n):
            vals[j, b] = (b >> j) & 1
    sim.write_across_shots(mask, vals)
    sim.do(c)
    out = {}
    for j, q in enumerate(watch):
        out[q] = np.asarray(sim.read_across_shots(km.q(q))).astype(int)
    # 逐比特恢复率
    init = {q: vals[j] for j, q in enumerate(watch)}
    rates = {}
    for q in watch:
        same = np.mean(out[q] == init[q])
        rates[q] = same
    return watch, rates

if __name__ == '__main__':
    lines = load_lines('/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_1102/busya_out/dqi.kmb')
    print('%-12s %-6s %-42s %-8s' % ('站点', '比特', '100% 干净的线', '数量'))
    print('-' * 80)
    all_clean = {}
    for s in SITES:
        watch, rates = analyze_site(lines, s)
        clean = [q for q in watch if rates[q] > 0.999]
        all_clean[s] = clean
        print('%-12d %-6d %-42s %-8d' % (s, len(watch), str(clean)[:42], len(clean)))
    print()
    print('=== 汇总 ===')
    counts = [len(v) for v in all_clean.values()]
    print(f'每站点的 100% 干净线数: min={min(counts)}, max={max(counts)}, 平均={np.mean(counts):.1f}')
    print(f'⇒ 若每站点 ≥6 根，可用「树形 22」；若只有 2 根，只能「滚动 32」')
