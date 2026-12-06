"""核对：我们的 gf12_mul_ref 与 kickmix 的 GF2Field(12) 是否是同一个域乘法。"""
import random
import sys

sys.path.insert(0, 'data/raw/verifiers/invsqrt')
sys.path.insert(0, 'experiments/tree_step1')

import kickmix as km
import importlib.util

spec = importlib.util.spec_from_file_location('g', 'experiments/tree_step1/gf12_mul.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

f = km.GF2Field(12)
random.seed(7)
bad = 0
for _ in range(200):
    a = random.randrange(1 << 12)
    b = random.randrange(1 << 12)
    ours = m.gf12_mul_ref(a, b)
    theirs = int(f.mul(a, b))
    if ours != theirs:
        bad += 1
        if bad <= 3:
            print('不一致 a=%04x b=%04x  我们 %04x  官方 %04x' % (a, b, ours, theirs))
print('对比 200 对，不一致 %d 对' % bad)
print('我们的 POLY12 = 0x%04X   官方 %s' % (m.POLY12, f))
