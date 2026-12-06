"""Step 4g：量子计数器加法器（L += C，C 是常量）。

BM 的 L 更新：L_new = r+1-L。在 GF(2) 上 -L = L，所以 L_new = (r+1) + L，
即「加常量 C = r+1」。

行波进位（ripple carry）：
    carry_0 = 1
    对每个 bit i（C 的二进制）：
        if C_i == 1:
            t = L_i & carry            # CCX → 1 T
            L_i ^= carry               # CX
            carry = t                  # 临时复用
        else:
            不操作（L_i 不变，carry 不变）

⇒ 5 位 = 5 CCX = 5 T

验证：L 从 0 开始，加 C，对比 (0 + C) & 0x1F
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1')
from builder2 import Builder2, to_lines
import kickmix as km


def add_const(b, L, C, nbits=5):
    """L += C（C 是 Python int 常量）。原地修改 L 的 wire。"""
    carry = b.alloc()          # carry wire，初值按 C 的 bit0 设
    # carry 初始 = 1（只要 C != 0）
    if C == 0:
        return
    b.ops.append(('XSET', carry, 1))
    for i in range(nbits):
        if (C >> i) & 1:
            t = b.alloc()
            b.ccx(L[i], carry, t)      # t = L_i & carry（1 T）
            b.cx(carry, L[i])          # L_i ^= carry
            # carry = t（把 t 的内容搬回 carry，然后 free t）
            b.cx(t, carry)             # carry ^= t
            # 但 carry 现在 = carry ^ t，不对！应该是 carry = t
            # 修正：先把 carry 清零（用两次 CX t→carry 的技巧）
            # 简化：直接把 t 当新 carry（free 旧 carry）
            b.free(carry)
            carry = t
    b.free(carry)


def add_const_clean(b, L, C, nbits=5):
    """干净版：L += C，carry 用「指针替换」而不是原地改。"""
    if C == 0:
        return
    carry = b.alloc()
    b.ops.append(('XSET', carry, 1))
    for i in range(nbits):
        if (C >> i) & 1:
            t = b.alloc()
            b.ccx(L[i], carry, t)      # t = L_i & carry
            b.cx(carry, L[i])          # L_i ^= carry
            b.free(carry)              # 旧 carry 不再需要（HMR 清零）
            carry = t
    b.free(carry)


def test(nbits_val, C, init_L):
    b = Builder2(nbits_val + 4)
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
    print('=== L += C（5 位）验证 ===')
    print('  L    C   期望  电路   T    Q   判定')
    print('-' * 45)
    cases = [(0, 1), (3, 1), (0, 2), (5, 3), (15, 1), (31, 1), (7, 8), (0, 31)]
    allok = True
    for init, C in cases:
        got, want, t, q = test(5, C, init)
        ok = got == want
        allok &= ok
        print(f'  {init:>2}  {C:>2}   {want:>3}   {got:>3}  {t:>3}  {q:>3}   {"✓" if ok else "✗"}')
    print()
    print(f'⇒ {"全部通过" if allok else "有错"}')
    print(f'  注：T = popcount(C)（C=1 → 1 T；C=31 → 5 T）')
