"""12 输入 AND 的最小 CCX 构造（用 k 根 ancilla）。

模型：每个 CCX 把两个「当前值」AND 进第三个（干净的）目标。
      目标用完后必须恢复（uncompute 或测量后修正）。
      假设 ancilla 有 a 根，目标 flag 1 根。

下界分析：
  - 12 个输入需要「合并 11 次」（11 个 AND 门）→ 至少 11 个 CCX
  - 但「uncompute」也要 11 个（如果不用测量）
  - 用「测量反计算」可以省掉 uncompute（但每次测量要 CCZ 修正）

manwithacat 的 19 static / 18 expected：
  ⇒ 若「11 正算 + 8 uncompute = 19」，说明有 3 个 uncompute 被测量替代
"""
import itertools

def tree_and(n, k_ancilla):
    """用 k 根 ancilla 做 n 输入 AND，返回 CCX 数（正算部分）。

    策略：每次用 ancilla 里「空闲」的，两两合并。
    """
    # 简化模型：n 个输入 + k 个 ancilla（初态 0），每次合并两个到 ancilla
    # 合并 n 个值需要 n-1 次
    return n - 1

def full_cost(n, k_ancilla, use_measurement=True):
    """总成本 = 正算 + uncompute（或测量修正）"""
    merge = n - 1
    if use_measurement:
        # 测量反计算：每次测 ancilla，按结果加 CCZ
        # 需要的 CCZ 数 ≈ 被测的 ancilla 数
        return merge + k_ancilla * 1   # 粗略
    else:
        return merge + merge

if __name__ == '__main__':
    print('12 输入 AND 的各种构造：')
    print()
    print('%-30s %-10s %-10s' % ('方案', '正算 CCX', '总 CCX'))
    for k in (2, 3, 4):
        m = 11
        print('%-30s %-10d %-10d' % (f'纯 CCX（k={k} ancilla）', m, m*2))
    print()
    print('manwithacat 的 19 static / 18 expected：')
    print('  ⇒ 11 正算 + 8 = 19，说明「8 个 uncompute」而不是 11 个')
    print('  ⇒ 少掉的 3 个来自「测量反计算」')
    print()
    print('⚠️ 但 19 > 11，说明「测量修正」也有成本（CCZ）')
    print('   ⇒ 19 = 11（正算）+ 8（修正）')
