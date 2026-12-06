"""单点金标准：用 kickmix 自己的相位追踪，拿 x=159 的相位，和 1/√x 比。"""
import sys, math
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/verifiers/invsqrt')
import numpy as np
import kickmix as km
import verify_submission_invsqrt as V

c = km.Circuit.from_file('/Users/yurentao/Documents/分析/kaggle/QC/submissions/v30/invsqrt.kmb')
reg = c.register_data
print('寄存器:', list(reg.keys()))
x_reg = list(reg['x'])
print(f'x 寄存器 {len(x_reg)} 位')

XS = [1, 2, 3, 159, 1000, 1234567]
S = len(XS)
bits = ((np.array(XS, dtype=np.uint64)[None, :] >>
         np.arange(len(x_reg), dtype=np.uint64)[:, None]) & 1) == 1

sim = km.Simulator(batch_size=S, debug_print=False, counting_operations=False, seed=0)
sim.clear_for_shot()
sim.write_across_shots(x_reg, bits)
sim.do(c)
print(f'\n{"x":>9}{"相位(turns)":>18}{"frac(1/√x)":>16}{"差":>12}')
for i, x in enumerate(XS):
    ph = sim.read_shot_phase(i)
    # read_shot_phase 返回什么单位？试着当「半圈」处理
    print(f'{x:>9}{ph!r:>18}', end='')
    fr = (1.0 / math.sqrt(x)) % 1.0
    print(f'{fr:>16.9f}')
