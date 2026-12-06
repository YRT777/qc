"""分析 trace 结果：找「S → σ 的切换」和「sweep 的输入输出」。

用法：跑完 trace 后，读 trace_summary.json
"""
import json, sys


def load():
    p = '/Users/yurentao/Documents/分析/kaggle/QC/experiments/trace_summary.json'
    return json.load(open(p))


def analyze(summ):
    print(f'快照数 = {len(summ)}')
    print()
    print('=== 每个 tag 的非零 wire 数（看数据量的变化）===')
    prev = None
    for i, s in enumerate(summ):
        tag = s['tag']
        n = s['n_nonzero']
        delta = '' if prev is None else f'（{n-prev:+d}）'
        if i < 40 or n - (prev or 0) != 0:
            print(f'  [{i:>3}] {tag:<45} {n:>4} 个非零 {delta}')
        prev = n
    print()
    print('=== 最大非零数（数据最多的阶段）===')
    top = sorted(summ, key=lambda x: -x['n_nonzero'])[:6]
    for s in top:
        print(f'  {s["tag"]:<45} {s["n_nonzero"]:>4} 个非零，前 20: {s["first20"][:10]}')


if __name__ == '__main__':
    analyze(load())
