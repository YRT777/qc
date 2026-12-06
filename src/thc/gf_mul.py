"""GF(2^12) 乘法的两种量子实现，用于比较 T 计数。

学校算法（shift-add）：
  c = 0
  for i in 0..11: if b[i]: c ^= (a << i)     # 每轮 12 个 CCX（控制 b[i]）
  ⇒ 12 × 12 = 144 个 CCX（不含模约简）

Karatsuba（递归 3 乘法）：
  把 12 位拆成两个 6 位：a = a1·x^6 + a0, b = b1·x^6 + b0
  z0 = a0·b0, z2 = a1·b1, z1 = (a0+a1)(b0+b1)
  c = z2·x^12 + (z1-z0-z2)·x^6 + z0
  ⇒ 3 个 6 位乘法，每个再分 3 个 3 位乘法 → 9 个 3 位乘法
  ⇒ 3 位乘法 = 3×3 = 9 个 CCX（学校）→ 总 9×9 = 81 个 CCX
  ⇒ 比 144 少 44%

这里只做「计数」，不生成真实电路（生成需要 ancilla 管理）。
"""
import numpy as np


def schoolbook_ccx(n=12):
    """学校算法：n 轮 × n 位 = n² 个 CCX（条件加）。"""
    return n * n


def karatsuba_ccx(n=12):
    """Karatsuba：T(n) = 3 T(n/2) + O(n)，到 3 位时用学校算法。"""
    def rec(k):
        if k <= 3:
            return k * k                     # 3 位学校 = 9
        half = k // 2
        return 3 * rec(half) + 2 * (k - 1)   # 3 个子乘法 + 加减（CX，不计 T）
    return rec(n)


def mod_reduction_ccx(n=12):
    """模约简（减去不可约多项式）：约 n 个 CCX（结果高 n 位非零时条件减）。"""
    return n


if __name__ == '__main__':
    for n in (12, 24):
        s = schoolbook_ccx(n); k = karatsuba_ccx(n); r = mod_reduction_ccx(n)
        print(f'GF(2^{n})：')
        print(f'  学校算法: {s:5d} CCX（+{r} 约简 = {s+r}）')
        print(f'  Karatsuba: {k:5d} CCX（+{r} 约简 = {k+r}）')
        print(f'  节省: {(1-(k+r)/(s+r))*100:.1f}%')
        print()
    # 应用到 892Q 的 dqi（unextract 占 54% T）
    print('=== 若 unextract 全是乘法 ===')
    T0 = 454945; unext = 225980
    ratio = (karatsuba_ccx(12)+12)/(schoolbook_ccx(12)+12)
    new_unext = int(unext * ratio)
    print(f'  当前 T = {T0:,}，unextract 部分 {unext:,}（{unext/T0*100:.0f}%）')
    print(f'  乘法换成 Karatsuba 后 unextract ≈ {new_unext:,}')
    print(f'  新 T ≈ {T0 - unext + new_unext:,}（{(new_unext-unext)/T0*100:+.1f}%）')
    print(f'  ⇒ ratio 提升 {((T0/(T0-unext+new_unext))**1)*100-100:.1f}%（Q 不变）')
