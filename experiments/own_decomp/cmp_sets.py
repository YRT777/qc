"""原电路 + 同一批偿还门，比较失败集合。"""
import sys
sys.path.insert(0,'experiments/own_decomp')
from judge import judge
import numpy as np
a=set(judge('/tmp/rc_606.kmb', verbose=False))     # 删块 + 偿还
print('删块+偿还 失败', len(a))
bad_only=set(judge('/tmp/one_606.kmb', verbose=False)) if True else set()
print('只删块 失败', len(bad_only))
print('交集', len(a & bad_only), '只在偿还版', len(a-bad_only), '只在删块版', len(bad_only-a))
