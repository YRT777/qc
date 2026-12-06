"""Step 4h：量子比较器（L <= K，K 是常量）。

算法（从高位到低位的前缀链）：
    eq = 1（高位都相等的标志）
    lt = 0（已经确定 L < K）
    for i from nbits-1 downto 0:
        neq_i = L_i ^ K_i
        if K_i == 1: lt |= eq & neq_i     # 高位相等 且 L_i=0 → L < K
        eq = eq & ~neq_i                   # 累积「相等」
    最终：L <= K ⟺ lt | eq

T 估计：每位 1 CCX（lt 的）+ 1 CCX（eq 更新）= 2 CCX/位
      只对 K_i=1 的位算 lt → T = popcount(K) + nbits
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1')
from builder2 import Builder2, to_lines
import kickmix as km


def le_const(b, L, K, nbits=5):
    """返回「L <= K」的标志 wire（0/1）。K 是 Python 常量。"""
    eq = b.alloc()
    b.ops.append(('XSET', eq, 1))          # eq = 1
    lt = b.alloc()                          # lt = 0

    for i in reversed(range(nbits)):
        Ki = (K >> i) & 1
        # neq = L_i ^ K_i
        neq = b.alloc()
        b.cx(L[i], neq)
        if Ki:
            b.ops.append(('XSET', neq, 1))  # neq ^= 1 → neq = ~L_i（当 K_i=1）
        # if Ki: lt |= eq & neq    （neq = ~L_i，eq & ~L_i = 高位相等且该位 0）
        if Ki:
            t = b.alloc()
            b.ccx(eq, neq, t)               # t = eq & neq（1 T）
            b.cx(t, lt)                     # lt ^= t
            b.free(t)
        # eq &= ~neq
        t2 = b.alloc()
        b.ccx(eq, neq, t2)                  # t2 = eq & neq（1 T）
        b.cx(t2, eq)                        # eq ^= t2 → eq &= ~neq
        b.free(t2)
        b.free(neq)

    # lt |= eq（L == K 也算 <=）
    b.cx(eq, lt)
    b.free(eq)
    return lt


def test(nbits_val, K, Lval):
    b = Builder2(nbits_val + 8)
    L = [b.alloc() for _ in range(nbits_val)]
    for i in range(nbits_val):
        if (Lval >> i) & 1:
            b.ops.append(('XSET', L[i], 1))
    flag = le_const(b, L, K, nbits_val)
    circ = km.Circuit('\n'.join(to_lines(b.ops)))
    sim = km.Simulator(1); sim.clear_for_shot(); sim.do(circ)
    got = 1 if sim.read_within_shot(km.q(flag), 0) else 0
    want = 1 if Lval <= K else 0
    t = circ.operation_statistics().num_toffoli_like
    return got, want, t


if __name__ == '__main__':
    print('=== 3 位比较器：全部 8×8 组合 ===')
    bad = 0
    for K in range(8):
        for Lval in range(8):
            got, want, t = test(3, K, Lval)
            if got != want:
                bad += 1
                if bad <= 5:
                    print(f'  L={Lval} K={K}: got={got} want={want} ✗')
    print(f'  64 组：{"全部通过" if bad==0 else f"{bad} 错"}')

    print()
    print('=== 5 位比较器：抽样（含边界）===')
    cases = [(0,0),(0,1),(1,0),(31,31),(31,0),(0,31),(15,16),(16,15),
             (17,16),(16,17),(7,8),(8,7),(34,35),(35,34),(2,1),(1,2)]
    bad2 = 0
    tval = 0
    for K, Lval in cases:
        got, want, t = test(5, K, Lval)
        tval = t
        ok = got == want
        if not ok: bad2 += 1
        print(f'  L={Lval:>2} K={K:>2}: {"<=" if want else ">"} 电路={got}  {"✓" if ok else "✗"}')
    print(f'  16 组：{"全部通过" if bad2==0 else f"{bad2} 错"}，T = {tval}')

    print()
    print('=== 实际用途：2L <= r（r = 0..69，L = 0..35）===')
    # 2L <= r 等价于 L <= floor(r/2)
    bad3 = 0
    for r in [0, 1, 2, 5, 10, 35, 50, 68, 69]:
        K = r // 2
        for Lval in [0, 1, 5, 17, 34, 35]:
            got, want, _ = test(5, K, Lval)
            real_want = 1 if 2*Lval <= r else 0
            if got != real_want:
                bad3 += 1
                print(f'  r={r} L={Lval}: got={got} want(2L<=r)={real_want} ✗')
    print(f'  54 组：{"全部通过" if bad3==0 else f"{bad3} 错"}')
