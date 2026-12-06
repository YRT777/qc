"""m 的更新：replace 时 m←1；否则 m←m+1。

m 是 3 位（0..7，实际只用 1..5）。

做法（同 L 的教训）：
  1) 存 m_old
  2) 算 NOT repl
  3) 清 m
  4) repl=1: m ← 1（设 bit0）
  5) repl=0: m ← m_old + 1（3 位增量加法，用 m_old 的副本）
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from bm4_final import BA

def m_update(mb, mold, repl, ba, bb=0):
    """m 更新"""
    L=[]
    # 1) 存 m_old
    for j in range(len(mb)):
        L.append(f'CX {mb[j]} {mold[j]}')
    # 2) NOT repl
    notr='q400'
    L.append(f'X {notr}')
    L.append(f'CX {repl} {notr}')
    # 3) 清 m
    for j in range(len(mb)):
        L.append(f'HMR {mb[j]} b{bb}'); bb+=1
    # 4) repl=1: m=1
    L.append(f'CX {repl} {mb[0]}')
    # 5) repl=0: m = m_old + 1（3 位增量：m[0]^=1, 进位链）
    #    m_old+1: bit0 翻转；如果 bit0=1 则 bit1 翻转；如果 bit0&bit1=1 则 bit2 翻转
    L.append(f'CCX {notr} {mold[0]} {mb[0]}')  # 错：m[0] 应该 = NOT m_old[0]
    # 正确：m[0] = notr XOR m_old[0]（如果 notr=1 则 m[0]=1-m_old[0]）
    # 用 CX: m[0] ^= notr; m[0] ^= m_old[0]
    return L

if __name__ == '__main__':
    print('⚠️ 增量加法要「条件内」，我的写法有 bug')
    print()
    print('正确做法：')
    print('  repl=0 时：m = m_old + 1')
    print('  ⇒ 用「条件加 1」：')
    print('    CCX notr mold[0] c1        (c1 = notr & mold[0])')
    print('    CX notr m[0]               (m[0] ^= notr)')
    print('    CX mold[0] m[0]            (m[0] ^= mold[0])  ⇒ m[0] = notr XOR mold[0]')
    print('    ... 进位链类似')
