"""Census v2：按「目标比特」分组找候选（更贴近 HW-09 的识别方式）。

HW-09 的目标：
  - 12 输入 AND：36 个 Toffoli，打同一个 flag 目标
  - 6 输入 AND：14 个 Toffoli，打同一个 flag 目标

识别：对每个目标比特，统计「打它的 CCX 数」+「涉及的不同控制比特数」。
  - 12 输入 AND ⇒ 控制的并集约 12 个，CCX 数约 36
  - 6 输入 AND ⇒ 控制的并集约 6 个，CCX 数约 14
"""
import sys, io, collections
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km


def load_lines(path):
    c = km.Circuit.from_file(open(path, 'rb'), format='kmb')
    buf = io.StringIO(); c.to_file(buf, format='kmx')
    return [l.strip() for l in buf.getvalue().split('\n')
            if l.strip() and not l.startswith(('REGISTER', 'APPEND'))]


def census_by_target(path):
    lines = load_lines(path)
    by_t = collections.defaultdict(list)     # target -> [(op, ctrl1, ctrl2, pos)]
    for i, l in enumerate(lines):
        if l.startswith('CCX '):
            p = l.split()
            by_t[p[3]].append((i, p[1], p[2]))
    print(f'{path.split("/")[-1]}: {len(by_t)} 个目标比特被 CCX 打过')
    print()
    # 按「CCX 数」排序，看有没有 36 / 14 这样的
    rows = sorted(by_t.items(), key=lambda x: -len(x[1]))
    print('%-10s %-8s %-10s %-12s %-10s' % ('目标', 'CCX数', '不同控制', 'ops范围', '猜测'))
    for t, v in rows[:18]:
        ctrls = set()
        for _, a, b in v: ctrls.add(a); ctrls.add(b)
        span = f'{v[0][0]:,}..{v[-1][0]:,}'
        guess = ''
        if 30 <= len(v) <= 42: guess = '12输入AND?'
        elif 12 <= len(v) <= 16: guess = '6输入AND?'
        print('%-10s %-8d %-10d %-12s %-10s' % (t, len(v), len(ctrls), span, guess))
    return by_t


if __name__ == '__main__':
    census_by_target('/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_1102/busya_out/dqi.kmb')
