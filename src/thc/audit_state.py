"""状态位审计：检查 4 轮 BM 的每个状态位，看有没有「被顺手清掉」。"""
import sys, inspect, re
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src/thc')
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import bm4_v8

# 状态位清单
STATE = {
    'C[0]': [f'q{16+j}' for j in range(4)],
    'C[1]': [f'q{20+j}' for j in range(4)],
    'C[2]': [f'q{24+j}' for j in range(4)],
    'C[3]': [f'q{28+j}' for j in range(4)],
    'B[0]': [f'q{32+j}' for j in range(4)],
    'B[1]': [f'q{36+j}' for j in range(4)],
    'b':    [f'q{48+j}' for j in range(4)],
    'L':    [f'q{64+j}' for j in range(3)],
    'm':    [f'q{67+j}' for j in range(3)],
}

L = bm4_v8.build_v7()
print(f'总行数: {len(L)}\n')
print('状态位的 HMR（清零）统计：')
print(f'{"状态":<8} {"位":<8} {"HMR 次数":<10} {"HMR 所在行（前3）"}')
print('-'*70)
for name, bits in STATE.items():
    for b in bits:
        # 找 HMR <b> 的行
        idx = [i for i,l in enumerate(L) if l.startswith(f'HMR {b} ')]
        if idx:
            print(f'{name:<8} {b:<8} {len(idx):<10} {idx[:3]}')
print()
print('注：每个状态位在每轮都会被清一次（用于「存→清→条件设」），')
print('    所以「4 轮 = 4 次 HMR」是正常的。多于 4 次说明有额外清零。')
