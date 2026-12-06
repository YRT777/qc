"""12 输入 AND，用「测量清除」代替「CCX 逆」（manwithacat 的核心技巧）。

关键：HMR（测量）是 Clifford，0 T。而 CCX 逆是 1 T。
      ⇒ 「清 ancilla」用测量，省下所有清的开销。

结构（3 根 ancilla t1,t2,t3）：
  阶段1：t1 = a1&a2                    (1)
         t2 = a3&a4                    (2)
         t1 = t1&t2                    (3)   t1 = a1..a4
         HMR t2   → 清（0 T），记经典比特 c2  ⇒ 但 t2 = a3a4 的值丢了
         ⚠️ 但「丢值」可以吗？如果后面要「恢复 t2 的原值」（它是借来的线），
            就需要「相位修正」：条件 CCZ（a3,a4,t2 的测量结果）
         ⇒ 每次测量 + 1 个 CCZ（如果 t2 是借来的有值线）

  manwithacat 的做法：t2 是「干净的」（初态 0），所以 HMR 后回 |0> 即可，
  不需要相位修正！这是「clean-wire obligation」的价值。

⇒ 所以：如果 ancilla 是「干净」的（|0> 初态），
   那么 `HMR` 清它 = 0 T，且不需要修正！
"""
def count_with_measurement(n_inputs=12, n_anc=3):
    """用测量清除的 12 输入 AND。
    树形：12 -> 6 -> 3 -> 2 -> 1
    每层用 ancilla，用完 HMR（0 T）
    """
    merges = n_inputs - 1        # 11 次合并 = 11 个 CCX
    # 每层需要的 ancilla 数 = 该层的「对数」
    # 12->6: 6 个，6->3: 3 个，3->2: 2 个（用 t 和 a 的余项），2->1: 1 个
    # 但 ancilla 可以「测完再用」⇒ 峰值需求 = 6
    return merges

if __name__ == '__main__':
    print('12 输入 AND（测量清除）:')
    print(f'  正算 CCX = {count_with_measurement()}（纯合并，无清开销）')
    print(f'  uncompute = HMR × 6（0 T）+ 相位修正 × 0（因为 ancilla 是干净的 |0>）')
    print(f'  ⇒ 总 = 11 T')
    print()
    print('但 manwithacat 说 19（不是 11）→ 说明「不是所有 ancilla 都干净」')
    print()
    print('⇒ 分情况：')
    print('  若 6 个 ancilla 全干净 ⇒ 11 T')
    print('  若只有 3 个干净（他说「flag + 2 scratch」）⇒ 需要更多')
    print()
    print('★ 重新理解他的话：')
    print('  「the flag target and two nearby scratch wires are clean」')
    print('  ⇒ 12 输入站点：flag(1) + 2 根 scratch = 3 根干净')
    print('  「the twelve-input construction costs 19 static」')
    print('  ⇒ 用 3 根干净 + 「条件干净」的其他线 ⇒ 19')
    print()
    print('⇒ 而 19 = 11（合并）+ 8（其他开销：清非干净 ancilla + 条件修正）')
