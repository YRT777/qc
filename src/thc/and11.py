"""12 输入 AND，树形 + HMR 清除（目标 11 T）。

关键：ancilla 干净（|0>）时，HMR 清除 = 0 T。
⇒ 总 T = 合并次数 = 12-1 = 11

结构（用 6 根 ancilla，t1..t6）：
  层1（12→6）：t1=a1&a2, t2=a3&a4, t3=a5&a6, t4=a7&a8, t5=a9&a10, t6=a11&a12   (6 CCX)
  层2（6→3）：t1=t1&t2, t3=t3&t4, t5=t5&t6   (3 CCX)
              HMR t2, t4, t6（清，0 T）
  层3（3→2）：t1=t1&t3   (1 CCX)
              HMR t3（0 T）
  层4（2→1）：flag ^= t1&t5   (1 CCX)
              HMR t1, t5（0 T）
  ⇒ 总 11 CCX
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

def build_and12(a, t, flag, bit_base):
    """a: 12 个输入线, t: 6 个 ancilla, flag: 目标, bit_base: 经典比特起始"""
    L = []
    # 层1（6 CCX）
    for i in range(6):
        L.append(f'CCX {a[2*i]} {a[2*i+1]} {t[i]}')
    # 层2（3 CCX + 3 HMR）
    L.append(f'CCX {t[0]} {t[1]} {t[0]}')   # 错：目标和控制不能重合
    return L

if __name__ == '__main__':
    # 先验证「CCX 目标必须干净」这个约束
    print('检查：CCX 的目标必须是 |0> 或可被 XOR 的')
    print('⇒ 层2 应该是：t1 = t1 & t2  ⇒ 但 t1 已有值，不能做目标')
    print('⇒ 必须用「第 7 根 ancilla」或者「用 t2 做目标」')
    print()
    print('重新设计：')
    print('  层1: t1=a1&a2 (1), t2=a3&a4 (2), t3=a5&a6 (3), u1=a7&a8, u2=a9&a10, u3=a11&a12')
    print('  层2: t1=t1&t2 → 需要第三个目标 ⇒ 用 u1 (但 u1 已用)')
    print()
    print('★ 关键约束：CCX 的「目标」必须为 |0>（或允许 XOR）')
    print('  而「部分积」都在 ancilla 里，不能直接「再 AND 到同一个」')
    print('  ⇒ 必须「n-1 个 ancilla」才能树形（每层一个）')
