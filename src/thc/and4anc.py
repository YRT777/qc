"""12 输入 AND，用 4 根 ancilla（3 组 4 输入 + 合并）。

策略：
  t1 = a1&a2&a3&a4   需要 2 层（t1 = a1&a2, 然后 t1 = t1&(a3&a4)）→ 但要第 5 根临时
  ⇒ 改为「每根 ancilla 链式累积」：
     t1 = a1&a2         (1)
     t1 = t1&a3  ← 不行，CCX 需要「两个控制」

  ⇒ 正确做法：4 输入 AND 用 2 根 ancilla
     t1 = a1&a2         (1)
     t2 = a3&a4         (2)
     t1 = t1&t2         (3)   ⇒ t1 = a1..a4
     t2 ^= a3&a4        (4)   清空 t2
  ⇒ 12 输入：
     (t1,t2) = a1..a4   (4 CCX)
     (t3,t2) = a5..a8   (4 CCX)  ← t2 复用
     (t4,t2) = a9..a12  (4 CCX)
     t1 = t1&t3         (1)
     t1 = t1&t4         (1)
     flag ^= t1         (1 CX)
  ⇒ 正算 14 CCX + uncompute 14 = 28
"""
def count_12_in_4anc():
    # 每组 4 输入 = 4 CCX（含清空 t2）
    per_group = 4
    groups = 3
    merge = 2          # t1=t1&t3, t1=t1&t4
    forward = per_group*groups + merge
    return forward, forward*2

if __name__ == '__main__':
    f, t = count_12_in_4anc()
    print(f'12 输入 AND（4 ancilla）：正算 {f} CCX，总 {t} CCX')
    print(f'  原电路 36 ⇒ 省 {36-t}/站点')
    print(f'  12 站点 ⇒ 省 {(36-t)*12} Toffoli')
    print()
    print('对比：')
    print(f'  滚动（2 ancilla）: 32 ⇒ 省 4/站点，48 总')
    print(f'  本方案（4 ancilla）: {t} ⇒ 省 {36-t}/站点，{(36-t)*12} 总')
    print(f'  manwithacat（19）: 19 ⇒ 省 17/站点，204 总')
    print()
    print('⇒ 若 t=28，达 manwithacat 的 (36-28)/(36-19) = %.0f%%' % ((36-28)/(36-19)*100))
