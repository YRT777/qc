"""Step 4h（修正）：2L <= r 的比较器（7 位直接比较，避免 floor(r/2) 溢出）。

做法：
1. 把 L（5 位）左移 1 位成 2L（7 位，高位补 0）
2. 直接比较 2L <= r（r 是常量，0..69，7 位）

T = 7 位比较（每位 1-2 CCX）≈ 7-10
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1')
from builder2 import Builder2, to_lines
import kickmix as km


def le_const(b, L, K, nbits):
    """L <= K（K 是常量）。返回标志 wire。"""
    eq = b.alloc()
    b.ops.append(('XSET', eq, 1))
    lt = b.alloc()
    for i in reversed(range(nbits)):
        Ki = (K >> i) & 1
        neq = b.alloc()
        b.cx(L[i], neq)
        if Ki:
            b.ops.append(('XSET', neq, 1))
            t = b.alloc()
            b.ccx(eq, neq, t)
            b.cx(t, lt)
            b.free(t)
        t2 = b.alloc()
        b.ccx(eq, neq, t2)
        b.cx(t2, eq)
        b.free(t2)
        b.free(neq)
    b.cx(eq, lt)
    b.free(eq)
    return lt


def le_2L_r(b, L, r, nbits=7):
    """返回「2L <= r」的标志（L 是 5 位）。"""
    two_L = [b.alloc() for _ in range(nbits)]
    for i in range(6):                 # L 是 6 位（0..35）
        b.cx(L[i], two_L[i + 1])       # 2L 的 bit i+1 = L 的 bit i
    flag = le_const(b, two_L, r, nbits)
    for w in two_L:
        b.free(w)
    return flag


def test_2L_r(r, Lval):
    b = Builder2(24)
    L = [b.alloc() for _ in range(6)]
    for i in range(6):
        if (Lval >> i) & 1:
            b.ops.append(('XSET', L[i], 1))
    flag = le_2L_r(b, L, r, nbits=7)
    circ = km.Circuit('\n'.join(to_lines(b.ops)))
    sim = km.Simulator(1); sim.clear_for_shot(); sim.do(circ)
    got = 1 if sim.read_within_shot(km.q(flag), 0) else 0
    want = 1 if 2 * Lval <= r else 0
    t = circ.operation_statistics().num_toffoli_like
    return got, want, t


if __name__ == '__main__':
    print('=== 2L <= r 全量验证（L=0..35, r=0..69）===')
    bad = 0
    total = 0
    tmax = 0
    for r in range(70):
        for Lval in range(36):
            got, want, t = test_2L_r(r, Lval)
            tmax = max(tmax, t)
            total += 1
            if got != want:
                bad += 1
                if bad <= 5:
                    print(f'  r={r} L={Lval}: got={got} want={want} ✗')
    print(f'  {total} 组：{"全部通过" if bad == 0 else f"{bad} 错"}')
    print(f'  T 最大 = {tmax}（39 篇说 2 T/值，我们略高但可接受）')
    print()
    print('=== 边界抽查（打印）===')
    for r, Lval in [(0,0),(0,1),(1,0),(1,1),(68,34),(68,35),(69,34),(69,35),(35,17),(35,18)]:
        got, want, t = test_2L_r(r, Lval)
        print(f'  r={r:>2} L={Lval:>2} (2L={2*Lval:>2}): {"<=" if want else ">"} 电路={got}  {"✓" if got==want else "✗"}')
