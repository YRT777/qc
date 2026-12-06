"""dqi 的 phase 级 T 分解（本项目第一次做）。

背景：dqi 电路自带 INFO_TAG，标注了每个阶段（extract / convert / scan / unconvert /
synthesis / unsynthesis / inverse12 / inverse24 / head_pivot / ...）。
官方计分用的 T 是「mean executed toffoli-like」，本脚本先给静态口径的分解
（静态 → 均值的比例约为 1,475/1,282 = 1.15，看 invsqrt 的经验）。

做法：把 .kmb 转成 .kmx 写到 experiments/dqi_trace/，然后逐行流式解析，
维护 tag 栈，把每个 toffoli-like 门归到「最内层 tag」和「最外层 tag」两个口径。

用法：python3 trace_phase.py <dqi.kmb> [输出目录]
"""
import sys, os, re, io, json
from collections import defaultdict
import kickmix as km

TOF = {'CCX', 'CSWAP', 'CCZ'}      # toffoli-like 三类
TAGRE = re.compile(r'INFO_TAG\s+"([^"]+)"')


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else 'submissions/v18/dqi.kmb'
    outdir = sys.argv[2] if len(sys.argv) > 2 else 'experiments/dqi_trace'
    os.makedirs(outdir, exist_ok=True)
    kmx = os.path.join(outdir, os.path.basename(src).replace('.kmb', '.kmx'))

    if not os.path.exists(kmx):
        print(f'[1/2] 转 .kmx → {kmx}', flush=True)
        c = km.Circuit.from_file(src)
        with open(kmx, 'w', encoding='utf-8') as f:
            c.to_file(f, format='kmx')
        print(f'      {os.path.getsize(kmx)/1e9:.2f} GB', flush=True)
    else:
        print(f'[1/2] 已存在 {kmx}（{os.path.getsize(kmx)/1e9:.2f} GB）', flush=True)

    print('[2/2] 流式解析 ...', flush=True)
    stack = []
    inner = defaultdict(int)           # 最内层 tag
    outer = defaultdict(int)           # 最外层 tag
    total = 0
    depth_max = 0
    nline = 0
    with open(kmx, 'r', encoding='utf-8', errors='replace') as f:
        for line in f:
            nline += 1
            if line.startswith('INFO_TAG'):
                m = TAGRE.search(line)
                if not m:
                    continue
                name = m.group(1)
                if name.startswith('@enter:'):
                    stack.append(name[7:])
                    depth_max = max(depth_max, len(stack))
                elif stack:
                    stack.pop()
                continue
            sp = line.find(' ')
            op = line[:sp] if sp > 0 else line.rstrip('\n')
            if op in TOF:
                total += 1
                if stack:
                    inner[stack[-1]] += 1
                    outer[stack[0]] += 1
                else:
                    inner['(untagged)'] += 1
                    outer['(untagged)'] += 1
    print(f'      行数 {nline:,}  最大嵌套 {depth_max}  静态 toffoli-like 合计 {total:,}', flush=True)

    def show(d, title, k=30):
        print(f'\n=== {title} ===')
        print(f"{'T':>9} {'占比':>7}  tag")
        for name, v in sorted(d.items(), key=lambda kv: -kv[1])[:k]:
            print(f'{v:>9,} {v/total*100:>6.2f}%  {name}')

    show(outer, '外层口径（顶层阶段）')
    show(inner, '内层口径（最内层 tag）')

    json.dump({'total_static_toffoli_like': total,
               'outer': dict(outer), 'inner': dict(inner)},
              open(os.path.join(outdir, os.path.basename(src) + '.phases.json'), 'w'),
              indent=2, ensure_ascii=False)
    print(f'\n已写 {outdir}/{os.path.basename(src)}.phases.json')


if __name__ == '__main__':
    main()
