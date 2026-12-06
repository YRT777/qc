"""Step 4j：变量加法器（L += C，C 是量子比特）。

用于 L 更新：L_new = L + (cond ? r+1 : 0)
即「C = (r+1) & cond」，C 是 6 个 wire。

全加器（3 CCX/位）：
    sum_i     = L_i ^ C_i ^ carry
    carry_out = (L_i & C_i) | (carry & (L_i ^ C_i)) = t1 ^ t2 ^ t3
    t1 = L_i & C_i
    t2 = L_i & carry
    t3 = C_i & carry
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1')
from gf12_mul import Builder
import kickmix as km


def to_lines(ops):
    out = []
    for op in ops:
        if op[0] == 'XSET':
            if op[2]:
                out.append(f'X q{op[1]}')
        elif op[0] == 'CCX':
            out.append(f'CCX q{op[1]} q{op[2]} q{op[3]}')
        elif op[0] == 'CX':
            out.append(f'CX q{op[1]} q{op[2]}')
        else:
            out.append(f'HMR q{op[1]} b0')
    return out


def add_var(b, L, C, nbits=6):
    """L += C（C 是 wire 列表，与 L 同宽）。原地修改 L。

    T = 3 × nbits（每位的三个 CCX）
    """
    carry = b.alloc()          # carry_0 = 0

    for i in range(nbits):
        Lold = b.alloc()
        b.cx(L[i], Lold)               # Lold = L_i

        # sum: L_i ^= C_i ^ carry
        b.cx(C[i], L[i])
        b.cx(carry, L[i])

        # carry_out = t1 ^ t2 ^ t3
        t1 = b.alloc()
        b.ccx(Lold, C[i], t1)          # t1 = L_i & C_i（1 T）
        t2 = b.alloc()
        b.ccx(Lold, carry, t2)         # t2 = L_i & carry（1 T）
        t3 = b.alloc()
        b.ccx(C[i], carry, t3)         # t3 = C_i & carry（1 T）
        b.cx(t1, carry)
        b.cx(t2, carry)
        b.cx(t3, carry)
        # 现在 carry = 旧carry ^ t1 ^ t2 ^ t3 ... 不对
        # 正确：carry_out = t1 ^ t2 ^ t3，而旧 carry 不该留
        # 因为旧 carry 已经用过了（在 sum 里）
        # ⇒ 需要把旧 carry 清零，再放 t1^t2^t3
        b.free(carry)                  # 旧 carry 释放（HMR 清零）
        # 新建一个 wire 当 carry，值 = t1^t2^t3
        nxt = carry
        # 但 carry 已 free，值还在（HMR 前）
        # ⇒ 改用「先算好 t1..t3 再一次性组装」
        carry = nxt

        b.free(Lold)
        b.free(t1); b.free(t2); b.free(t3)


def add_var_clean(b, L, C, nbits=6):
    """干净版：用「新 wire 当 carry」的方式。"""
    carry = b.alloc()           # carry_0 = 0
    for i in range(nbits):
        Lold = b.alloc()
        b.cx(L[i], Lold)

        # sum
        b.cx(C[i], L[i])
        b.cx(carry, L[i])

        # carry_out 用新 wire
        nxt = b.alloc()
        t1 = b.alloc(); b.ccx(Lold, C[i], t1)      # 1 T
        t2 = b.alloc(); b.ccx(Lold, carry, t2)     # 1 T
        t3 = b.alloc(); b.ccx(C[i], carry, t3)     # 1 T
        b.cx(t1, nxt); b.cx(t2, nxt); b.cx(t3, nxt)
        b.free(t1); b.free(t2); b.free(t3)
        b.free(carry)
        b.free(Lold)
        carry = nxt
    b.free(carry)


def test_var(nbits_val, Lval, Cval):
    b = Builder(20)
    L = [b.alloc() for _ in range(nbits_val)]
    C = [b.alloc() for _ in range(nbits_val)]
    for i in range(nbits_val):
        if (Lval >> i) & 1:
            b.ops.append(('XSET', L[i], 1))
        if (Cval >> i) & 1:
            b.ops.append(('XSET', C[i], 1))
    add_var_clean(b, L, C, nbits_val)
    circ = km.Circuit('\n'.join(to_lines(b.ops)))
    sim = km.Simulator(1); sim.clear_for_shot(); sim.do(circ)
    got = sum((1 if sim.read_within_shot(km.q(L[i]), 0) else 0) << i for i in range(nbits_val))
    want = (Lval + Cval) & ((1 << nbits_val) - 1)
    t = circ.operation_statistics().num_toffoli_like
    return got, want, t


if __name__ == '__main__':
    print('=== 变量加法器（6 位）全量抽样 ===')
    print('  L     C    期望   电路   T   判定')
    print('-' * 40)
    import random
    rnd = random.Random(9)
    cases = [(0,0),(0,1),(1,1),(35,1),(35,34),(63,1),(31,32),(10,20),(0,63),(63,0)]
    cases += [(rnd.randrange(64), rnd.randrange(64)) for _ in range(20)]
    allok = True
    tval = 0
    for Lv, Cv in cases:
        got, want, t = test_var(6, Lv, Cv)
        ok = got == want
        allok &= ok
        tval = t
        if not ok or len(cases) <= 12:
            print(f'  {Lv:>2}  {Cv:>2}   {want:>3}   {got:>3}  {t:>3}   {"✓" if ok else "✗"}')
    print()
    print(f'⇒ {len(cases)} 组：{"全部通过" if allok else "有错"}，T = {tval}（预期 3×6=18）')
