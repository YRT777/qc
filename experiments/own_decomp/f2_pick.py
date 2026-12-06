"""取 b1408 在 t=24000 的那一项表达式。"""
import sys, itertools
import numpy as np
sys.path.insert(0,'experiments/own_decomp')
from f2_all import state_at, solve, bits, to_int
import numpy as np
W=state_at(24000)
NQ=36
# 重算 v
W0=state_at(24616)   # b1408 的 HMR 位置
vi=to_int(W0[24].astype(bool))
print('v 为 1 比例', W0[24].mean())
s=solve(vi, W)
print('表达式项数', len(s) if s else None)
print('各项:', s)
