"""在「满足两线性方程」的 512 子集里，找非线性条件。

方法：对每个 2 阶单项式（q_a & q_b），测「在所有恢复样本里是否恒为 0」
      （若是，则该单项式 = 0 是必要条件）。
"""
import sys, itertools, re, numpy as np
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src/thc')
from flow import load_lines, sim_segment

KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'

def analyze(site):
    lines = load_lines('/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_1102/busya_out/dqi.kmb')
    QRE = re.compile(r'\bq(\d+)\b')
    watch = set()
    for i in range(site, site+40):
        for m in QRE.findall(lines[i]): watch.add(int(m))
    watch = sorted(watch); n = len(watch); idx = {q:i for i,q in enumerate(watch)}
    # 先算 scratch（用两次仿真）
    r0 = sim_segment(lines, site, site+40, watch, {q:0 for q in watch})
    r1 = sim_segment(lines, site, site+40, watch, {q:1 for q in watch})
    scratch = [q for q in watch if r0[q]==0 and r1[q]==1]
    # 穷举
    data = []
    for bits in itertools.product([0,1], repeat=n):
        init = {q:b for q,b in zip(watch,bits)}
        out = sim_segment(lines, site, site+40, watch, init)
        ok = all(out[q]==init[q] for q in scratch)
        data.append((bits, ok))
    return watch, scratch, data

if __name__ == '__main__':
    site = 56241351
    watch, scratch, data = analyze(site)
    n = len(watch); idx = {q:i for i,q in enumerate(watch)}
    print(f'站点 @{site}: {n} 比特, scratch={scratch}')
    print(f'  恢复 {sum(1 for _,o in data if o)}/{len(data)}')
    print()
    # 只保留「满足两线性方程」的子集
    lin = lambda b: b[idx[788]]==b[idx[790]] and b[idx[789]]==b[idx[791]]
    sub = [(b,o) for b,o in data if lin(b)]
    print(f'  线性子集: {len(sub)} 个，恢复 {sum(1 for _,o in sub if o)}')
    print()
    # 对每个 2 阶项：在恢复样本里是否恒 0
    oks = [b for b,o in sub if o]
    print('=== 在恢复样本里「恒为 0」的 2 阶单项式（必要条件）===')
    found = []
    for i in range(n):
        for j in range(i+1, n):
            if all(b[i]==0 or b[j]==0 for b in oks):
                found.append((watch[i], watch[j]))
    print(f'  找到 {len(found)} 个：')
    for a,b in found[:20]:
        print(f'    q{a} & q{b} = 0')
    print()
    # 用这些条件做「必要性检验」：恢复样本是否全满足
    if found:
        allok = all(any(b[idx[a]]==0 or b[idx[b]]==0 for a,b in found) for b in oks)
        print(f'  恢复样本全满足这些条件: {allok}')
