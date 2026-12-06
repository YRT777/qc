"""12 输入 AND：滚动 + HMR 清除（11 T）。用 2 根干净 ancilla。

验证：真值 + T 计数 + ancilla 恢复（HMR 后应为 |0>）。
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

def build_and12(a, t, t2, flag, bits):
    """a: 12 输入线（q0..q11），t/t2: 干净 ancilla，flag: 目标，bits: 经典比特名"""
    L = []
    L.append(f'CCX {a[0]} {a[1]} {t}')                    # t = a1&a2
    for k in range(1, 6):                                  # 5 组（a3..a12）
        L.append(f'CCX {a[2*k]} {a[2*k+1]} {t2}')          # t2 = a(2k+1)&a(2k+2)
        L.append(f'CCX {t} {t2} {t}')                      # t = t & t2  ← 错：t 是控制也是目标！
        L.append(f'HMR {t2} b{bits+k-1}')
    L.append(f'CX {t} {flag}')
    return L

if __name__ == '__main__':
    # 先确认「t = t & t2」是非法（目标不能是控制）
    print('检查「t = t & t2」：CCX t t2 t → 目标和第一个控制相同 → 非法')
    print()
    print('⇒ 需要「第三根 ancilla」做中转：')
    print('   CCX t t2 t3   (t3 = t&t2)')
    print('   CX t3 t       (t ^= t&t2 → t = t XOR (t&t2)，若 t=1 则变 0... 不对)')
    print()
    print('★ 正确做法：用「两两合并」而非「累积」：')
    print('   层1: t1=a1&a2, t2=a3&a4, t3=a5&a6, t4=a7&a8, t5=a9&a10, t6=a11&a12  (6 CCX)')
    print('   层2: 需要 6 个新目标 → 但可以 HMR 释放层1的？不行（还要用）')
    print()
    print('⇒ 结论：「滚动累积」需要 3 根（t 累积、t2 临时、t3 中转）')
    print('   而「层2」的合并同样需要新目标')
    print()
    print('★ 真正的下界分析：')
    print('  每个 CCX 需要「干净目标」⇒ 每层都要新 ancilla')
    print('  12 输入树形峰值 = 6 个 ancilla（第一层）')
    print('  ⇒ 若只有 2 根，必须「分批 + 测量」：测掉的部分积变经典，不能再合并')
    print('  ⇒ 所以「2 根 ancilla 做不到 11」')
