"""GF(2^12) 乘法：Karatsuba 的可逆电路（原地累加，108 CCX）。

寄存器：a=q0..q11, b=q12..q23, c=q24..q47（24 位结果）
临时：t=q48..q59（12 位，复用 c 的高位？这里先单独给）

步骤：
  1) c[0..11] += a0·b0                          36 CCX
  2) c[12..23] += a1·b1                         36 CCX
  3) c[6..17] += (a0+a1)·(b0+b1)                36 CCX（a0+a1, b0+b1 用 CX 临时算）
  4) c[6..17] -= a0·b0（已在 c[0..11]）→ 用 CX 从 c[0..11] 复制？不对
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

N=12; H=6

def karatsuba_lines(a0=0, b0=12, c0=24, t0=48):
    """a: a0..a0+11, b: b0..b0+11, c: c0..c0+23, t: t0..t0+11（临时）"""
    L=[]
    # 临时：a0+a1, b0+b1 存到 t[0..5], t[6..11]
    for i in range(H):
        L.append(f'CX q{a0+i} q{t0+i}')          # t[i] = a_low[i]
        L.append(f'CX q{a0+H+i} q{t0+i}')        # t[i] ^= a_high[i]  ⇒ t = a0+a1
        L.append(f'CX q{b0+i} q{t0+H+i}')        # t[H+i] = b_low[i]
        L.append(f'CX q{b0+H+i} q{t0+H+i}')      # ⇒ t = b0+b1
    # 1) c[0..11] += a_low · b_low （6×6 = 36 CCX）
    for i in range(H):
        for j in range(H):
            L.append(f'CCX q{b0+j} q{a0+i} q{c0+i+j}')
    # 2) c[12..23] += a_high · b_high （36 CCX）
    for i in range(H):
        for j in range(H):
            L.append(f'CCX q{b0+H+j} q{a0+H+i} q{c0+12+i+j}')
    # 3) c[6..17] += (a0+a1)·(b0+b1) （36 CCX）
    for i in range(H):
        for j in range(H):
            L.append(f'CCX q{t0+H+j} q{t0+i} q{c0+6+i+j}')
    # 4) 修正：z1 里多算了 z0 和 z2，要减掉
    #    z0 在 c[0..11]（低 6 位）+ 高 6 位在 c[6..11]
    #    简化：直接「再算一次 z0、z2，从 c[6..17] 减」
    for i in range(H):
        for j in range(H):
            L.append(f'CCX q{b0+j} q{a0+i} q{c0+6+i+j}')       # 减 z0（GF 加法自逆）
    for i in range(H):
        for j in range(H):
            L.append(f'CCX q{b0+H+j} q{a0+H+i} q{c0+6+i+j}')   # 减 z2
    # 5) 清理临时 t
    for i in range(H):
        L.append(f'CX q{a0+H+i} q{t0+i}')
        L.append(f'CX q{a0+i} q{t0+i}')
        L.append(f'CX q{b0+H+i} q{t0+H+i}')
        L.append(f'CX q{b0+i} q{t0+H+i}')
    return L

if __name__ == '__main__':
    L = karatsuba_lines()
    ccx=sum(1 for x in L if x.startswith('CCX'))
    cx=sum(1 for x in L if x.startswith('CX '))
    print(f'Karatsuba 原地: {ccx} CCX + {cx} CX')
    print(f'  学校: 144 CCX')
    print(f'  ⇒ 反而更多？因为第 4 步又算了 z0/z2（72 CCX）')
    print()
    print('⚠️ 问题：Karatsuba 的第 4 步（减 z0/z2）又花了 72 CCX')
    print('   总 = 36+36+36+72 = 180 > 144')
    print()
    print('⇒ 正确做法：Karatsuba 的收益要求「减法用 CX（不需要重算）」')
    print('   但 z0/z2 是「CCX 的结果」，要从 c 里减，需要「c[6..17] ^= c[0..11] 的对应位」')
    print('   ⇒ 那需要「c 的位之间 CNOT」（可以！）')
