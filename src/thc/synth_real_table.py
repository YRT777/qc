"""用真实 curvature_table.json 跑 Z3 合成（256 行 × 12 输出），看 AND 数。

对比：当前电路用 QROM 装载（约 188 T），若 AND 级联更省就有空间。
"""
import json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

T = Path('/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/'
         'invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/gate/curvature_table.json')
d = json.load(open(T))
tab = np.array(d['table'], dtype=np.int64)
print(f'表: {len(tab)} 项，位宽 {int(tab.max()).bit_length()}，唯一值 {len(np.unique(tab))}')
print(f'  前 8 项: {tab[:8]}')
print()

# 提取 12 个输出位的 256 位真值
L = len(tab)
truth = []
for b in range(12):
    bits = ((tab >> b) & 1).astype(np.int64)
    # 打包成十六进制（低位在前）
    val = 0
    for i, x in enumerate(bits):
        if x: val |= (1 << i)
    truth.append(val)
print('12 个输出位的真值（hex）:')
for b, v in enumerate(truth):
    print(f'  bit{b}: 0x{v:064x}')

# 写入临时 SMT 输入给 v4 脚本（v4 用默认 selector，需要改）
print()
print('⇒ 下一步：把 truth 注入 synth_z3_v4（替换默认 selectors），跑 --rows 256 --outputs 12')
np.savez('/tmp/real_table_truth.npz', truth=np.array(truth, dtype=object))
print('   已存 /tmp/real_table_truth.npz')
