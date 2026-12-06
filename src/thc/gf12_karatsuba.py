"""GF(2^12) 乘法：Karatsuba 版本（11 分裂：12 = 6+6）。

Karatsuba（12 → 3 个 6 位乘法）：
  a = a1·x^6 + a0, b = b1·x^6 + b0
  z0 = a0·b0, z2 = a1·b1, z1 = (a0+a1)(b0+b1)
  c = z2·x^12 + (z1-z0-z2)·x^6 + z0

6 位乘法 = 36 CCX（学校）⇒ 3×36 = 108 CCX + 加法（CX，0 T）
⇒ 108 CCX vs 144（省 25%）

但需要临时寄存器（6 位 × 几个），可以用结果寄存器的高位。
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

N = 12; HALF = 6

def gf6_mul_ccx():
    return HALF * HALF   # 36

def karatsuba_ccx():
    return 3 * gf6_mul_ccx()   # 108

if __name__ == '__main__':
    print('Karatsuba（12→6→学校）：')
    print(f'  3 × 6² = {karatsuba_ccx()} CCX')
    print(f'  学校算法: {N*N} CCX')
    print(f'  省: {(1-karatsuba_ccx()/(N*N))*100:.1f}%')
    print()
    print('⚠️ 但需要临时寄存器：')
    print('  z0, z1, z2 各 12 位 = 36 位临时')
    print('  或「原地累加」（先算 z0，再算 z2 累加到 x^12，再算 z1 修正）')
    print()
    # 实际可用的 ancilla：结果寄存器 c 有 24 位，模约简后高 12 位回 |0>
    print('可复用的 ancilla：c 的高 12 位（模约简后回 |0>）')
    print('  ⇒ 需要 36 位，但只有 12 位可用')
    print('  ⇒ 需要「分两批」或「原地累加」（不并行算 z0/z1/z2）')
    print()
    print('⇒ 原地累加版本：')
    print('  1) 算 z0 = a0·b0，累加到 c[0..11]                 36 CCX')
    print('  2) 算 z2 = a1·b1，累加到 c[12..23]                36 CCX')
    print('  3) 算 z1 = (a0+a1)(b0+b1)，累加到 c[6..17]，再减 z0、z2   36 CCX + CX')
    print(f'  总 = 108 CCX（vs 144）')
