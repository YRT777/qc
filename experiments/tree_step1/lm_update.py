"""Step 4k（简化）：只验证 L/m 的条件更新（隔离，不受 σ 影响）。

L 更新：L += (r+1) & cond
m 更新：cond ? 1 : m+1
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1')
from gf12_mul import Builder
from counter_add_var import add_var_clean
from counter_add2 import add_const_clean
import kickmix as km

NL = 6
NM = 6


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


def l_update(b, L, r, cond, nbits=NL):
    """L += (r+1) & cond"""
    C = [b.alloc() for _ in range(nbits)]
    for i in range(nbits):
        if (r + 1) >> i & 1:
            b.cx(cond, C[i])          # C_i = cond
    add_var_clean(b, L, C, nbits)
    for w in C:
        b.free(w)


def m_update(b, m, cond, nbits=NM):
    """m = cond ? 1 : m+1"""
    m1 = [b.alloc() for _ in range(nbits)]
    for i in range(nbits):
        b.cx(m[i], m1[i])
    add_const_clean(b, m1, 1, nbits)    # m1 = m+1

    # 关键：先把 m 严格变成 m1（m ^= (m ^ m1)，不是 m ^= m1）
    for i in range(nbits):
        t = b.alloc()
        b.cx(m[i], t)               # t = m
        b.cx(m1[i], t)              # t = m ^ m1
        b.cx(t, m[i])               # m ^= t → m = m1
        b.free(t)

    # m ^= cond & (m1 ^ target)，target = 1
    for i in range(nbits):
        target_bit = 1 if i == 0 else 0
        # diff = m1[i] ^ target_bit
        d = b.alloc()
        b.cx(m1[i], d)
        if target_bit:
            b.ops.append(('XSET', d, 1))    # d ^= 1
        # m[i] ^= cond & diff
        t = b.alloc()
        b.ccx(cond, d, t)
        b.cx(t, m[i])
        b.free(d); b.free(t)
    for w in m1:
        b.free(w)


def test(Lv, mv, r, condv):
    b = Builder(20)
    L = [b.alloc() for _ in range(NL)]
    m = [b.alloc() for _ in range(NM)]
    cond = b.alloc()
    for i in range(NL):
        if (Lv >> i) & 1:
            b.ops.append(('XSET', L[i], 1))
    for i in range(NM):
        if (mv >> i) & 1:
            b.ops.append(('XSET', m[i], 1))
    if condv:
        b.ops.append(('XSET', cond, 1))

    l_update(b, L, r, cond)
    m_update(b, m, cond)

    circ = km.Circuit('\n'.join(to_lines(b.ops)))
    sim = km.Simulator(1); sim.clear_for_shot(); sim.do(circ)
    gotL = sum((1 if sim.read_within_shot(km.q(L[i]), 0) else 0) << i for i in range(NL))
    gotm = sum((1 if sim.read_within_shot(km.q(m[i]), 0) else 0) << i for i in range(NM))
    wantL = (Lv + ((r + 1) & (0x3F if condv else 0))) & ((1 << NL) - 1)
    wantm = 1 if condv else ((mv + 1) & ((1 << NM) - 1))
    t = circ.operation_statistics().num_toffoli_like
    return gotL, wantL, gotm, wantm, t


if __name__ == '__main__':
    print('=== L/m 条件更新验证 ===')
    print('  L   m  r  cond | L期望 L电路 m期望 m电路  T  判定')
    print('-' * 62)
    cases = [
        (0, 1, 0, 0), (0, 1, 0, 1), (0, 1, 1, 1), (1, 1, 3, 1),
        (3, 2, 5, 1), (5, 3, 10, 1), (10, 4, 20, 0), (20, 5, 41, 1),
        (31, 6, 63, 1), (31, 6, 63, 0), (0, 63, 0, 0), (0, 63, 0, 1),
        (35, 7, 69, 1), (35, 7, 69, 0),
    ]
    allok = True
    tmax = 0
    for Lv, mv, r, cv in cases:
        gL, wL, gm, wm, t = test(Lv, mv, r, cv)
        okL, okm = gL == wL, gm == wm
        ok = okL and okm
        allok &= ok
        tmax = max(tmax, t)
        print(f'  {Lv:>2}  {mv:>2}  {r:>2}  {cv}    | {wL:>3}  {gL:>3}  {wm:>3}  {gm:>3}  {t:>3}  {"✓" if ok else "✗"}')
        if not ok:
            print(f'      L: got={gL} want={wL}   m: got={gm} want={wm}')
    print()
    print(f'⇒ {len(cases)} 组：{"全部通过" if allok else "有错"}，T 最大 = {tmax}')
    print('  预期：L 更新 6（掩码）+ 18（变量加法）= 24；m 更新 6（+1）+ 12（选择）= 18')
    print('  ⇒ 合计约 42 T/轮')
