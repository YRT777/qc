"""12 输入 AND 的纯 CCX 模板（22 个 CCX），用 2 根 ancilla。

结构：
  阶段1：anc1 = a1&a2, anc2 = a3&a4, anc1 = anc1&anc2         (3 CCX)  ⇒ anc1 = a1a2a3a4
  阶段2：anc2 = a5&a6, anc2 = anc2&a7（需要第三根？）
  ⇒ 用「滚动累加」：anc1 累积，anc2 临时
      anc1 = a1&a2                                    (1)
      anc2 = a3&a4                                    (2)
      anc1 = anc1 & anc2                              (3)  anc1 = a1a2a3a4
      anc2 = a5&a6                                    (4)  （anc2 已被释放？不，它还持有 a3a4）
      ⇒ 问题：anc2 不能直接复用（它还有值）
"""
import itertools

def build_tree_and(inputs, ancillas, flag):
    """用滚动累加构造 n 输入 AND。
    inputs: 输入比特列表（n 个）
    ancillas: ancilla 列表（k 个，初态 0）
    flag: 目标比特（初态 0，结果 ^= AND）
    返回 (lines, n_ccx)

    策略：两两合并成对，再合并对
    """
    L = []
    ccx = 0
    cur = list(inputs)        # 当前层（值）
    level = 0
    while len(cur) > 1:
        nxt = []
        i = 0
        while i + 1 < len(cur):
            tgt = ancillas[level % len(ancillas)]
            L.append(f'CCX {cur[i]} {cur[i+1]} {tgt}')
            ccx += 1
            nxt.append(tgt)
            i += 2
        if i < len(cur):
            nxt.append(cur[i])
        cur = nxt
        level += 1
        if len(cur) == 1: break
    # 最后一步：cur[0] 就是 AND（但它在 ancilla 里）
    # 需要把它 XOR 进 flag
    if cur[0] != flag:
        L.append(f'CX {cur[0]} {flag}')
    # uncompute：逆序撤销所有 CCX
    L += [l.replace('CCX', 'CCX') for l in reversed(L[:-1])]
    return L, ccx

if __name__ == '__main__':
    # 12 输入（q0..q11），2 ancilla（q100, q101），flag（q102）
    inputs = [f'q{i}' for i in range(12)]
    anc = ['q100', 'q101']
    flag = 'q102'
    L, ccx = build_tree_and(inputs, anc, flag)
    print(f'12 输入 AND（2 ancilla）：{ccx} 个 CCX（正算），总 {len([x for x in L if x.startswith("CCX")])} 个')
    print()
    print('⚠️ 但「树形」每层用不同的 ancilla，2 根不够（第 2 层就要 3 根）')
    print('⇒ 需要「滚动累加」策略（anc1 累积，anc2 临时，每次释放 anc2）')
    print()
    print('滚动累加：')
    print('  anc1 = a1&a2                       (1)')
    print('  anc2 = a3&a4                       (2)')
    print('  anc1 = anc1&anc2                   (3)   anc1=a1a2a3a4')
    print('  anc2 = a5&a6                       (4)   ← 但 anc2 还持有 a3a4！')
    print()
    print('⇒ 必须先释放 anc2：anc2 ^= a3&a4（1 个 CCX）')
    print('   或「用第三根 ancilla」')
