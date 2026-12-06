"""Step 4g（修正）：量子计数器加法器（正确的行波进位）。

正确的全加器逻辑（GF(2)）：
    sum_i     = L_i ^ C_i ^ carry_in
    carry_out = (L_i & C_i) | (carry_in & (L_i ^ C_i))

当 C_i = 0：
    sum = L_i ^ carry,      carry_out = L_i & carry        （1 CCX）
当 C_i = 1：
    sum = ~(L_i ^ carry),   carry_out = L_i | carry = L_i ^ carry ^ (L_i & carry)
    ⇒ 1 CCX（L_i&carry）+ 2 CX（sum 的翻转和 carry 的组装）+ 1 X（翻转）

实现要点：先算 t = L_i & carry（用 L_i 原值），再更新 L_i 和 carry。
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1')
from builder2 import Builder2, to_lines
import kickmix as km


def add_const(b, L, C, nbits=5):
    """L += C（C 是 Python 常量）。原地修改 L。

    T = popcount(C) × 1 + (nbits - popcount(C)) × 1 = nbits（每位的 CCX 都是 1）
    """
    if C == 0:
        return
    carry = b.alloc()
    b.ops.append(('XSET', carry, 1))       # carry_in[0] = 1

    for i in range(nbits):
        # t = L_i & carry（用 L_i 当前值）
        t = b.alloc()
        b.ccx(L[i], carry, t)              # 1 T

        if (C >> i) & 1 == 0:
            # carry_out = L_i & carry = t（已经算好）
            b.free(carry)                  # 旧 carry 释放（HMR）
            carry = t
            # sum: L_i ^= carry（旧 carry）—— 但旧 carry 已 free！
            # ⚠️ 顺序错：必须先 L_i ^= carry，再替换 carry
            raise RuntimeError('should not happen')
        else:
            # C_i = 1: sum = L_i ^ carry ^ 1
            b.cx(carry, L[i])              # L_i ^= carry
            b.ops.append(('XSET', L[i], 1))  # L_i ^= 1（X 门，等价于 ^=1）
            # carry_out = L_i_old | carry = L_i_old ^ carry ^ (L_i_old & carry) = t ^ L_i_old ^ carry
            # 但 L_i_old 已被改（^= carry ^ 1）→ L_i_new = L_i_old ^ carry ^ 1
            # L_i_old = L_i_new ^ carry ^ 1
            # 组装 carry_out：用 t 加 L_i_old 和 carry
            b.cx(t, L[i])                  # 先把 L_i 恢复成 L_i_old：L_i ^= t? 不对
            b.cx(t, L[i])
            b.ops.append(('XSET', L[i], 1))
            # 上面乱了，改用「两个临时分别保存」的干净写法


def add_const_clean(b, L, C, nbits=5):
    """干净版：先算所有 carry，再统一更新 L。用 nbits+1 个 carry wire。"""
    if C == 0:
        return
    # carries[0] = 1（常量）
    carries = [b.alloc()]        # carry_0 = 0（C_0 的 1 通过 C_i 进入，不需要额外 carry）

    for i in range(nbits):
        ci = (C >> i) & 1
        Lold = b.alloc()
        b.cx(L[i], Lold)                   # Lold = L_i（复制）

        t = b.alloc()
        b.ccx(Lold, carries[i], t)         # t = L_i & carry（1 T）

        # sum_i = L_i ^ C_i ^ carry
        b.cx(carries[i], L[i])             # L_i ^= carry
        if ci:
            b.ops.append(('XSET', L[i], 1))  # L_i ^= 1（X）

        # carry_out：
        nxt = b.alloc()
        if ci == 0:
            b.cx(t, nxt)                   # carry_out = t
        else:
            # carry_out = L_i | carry = t ^ Lold ^ carry
            b.cx(t, nxt)
            b.cx(Lold, nxt)
            b.cx(carries[i], nxt)
        carries.append(nxt)

        b.free(Lold)
    for c in carries:
        b.free(c)


def test(nbits_val, C, init_L):
    b = Builder2(nbits_val + 6)
    L = [b.alloc() for _ in range(nbits_val)]
    for i in range(nbits_val):
        if (init_L >> i) & 1:
            b.ops.append(('XSET', L[i], 1))
    add_const_clean(b, L, C, nbits_val)
    circ = km.Circuit('\n'.join(to_lines(b.ops)))
    sim = km.Simulator(1); sim.clear_for_shot(); sim.do(circ)
    got = sum((1 if sim.read_within_shot(km.q(L[i]), 0) else 0) << i for i in range(nbits_val))
    want = (init_L + C) & ((1 << nbits_val) - 1)
    t = circ.operation_statistics().num_toffoli_like
    return got, want, t, circ.num_qubits


if __name__ == '__main__':
    print('=== L += C（5 位）验证（修正版）===')
    print('  L    C   期望  电路   T    Q   判定')
    print('-' * 45)
    cases = [(0, 1), (3, 1), (0, 2), (5, 3), (15, 1), (31, 1), (7, 8), (0, 31),
             (1, 1), (2, 1), (7, 1), (16, 15), (0, 16), (12, 5)]
    allok = True
    for init, C in cases:
        got, want, t, q = test(5, C, init)
        ok = got == want
        allok &= ok
        print(f'  {init:>2}  {C:>2}   {want:>3}   {got:>3}  {t:>3}  {q:>3}   {"✓" if ok else "✗"}')
    print()
    print(f'⇒ {"全部通过" if allok else "有错"}')
    print(f'  注：T = 5（每位 1 个 CCX），与 C 的 popcount 无关')
