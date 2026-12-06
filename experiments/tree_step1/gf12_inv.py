"""Step 4b：GF(2^12) 求逆（Itoh-Tsujii），验证成本与真值。

关键洞察：
- Fermat: a^(2^12-2) 需要 23 次乘法（11 平方 + 12 乘，若平方不免费）
- 但 GF(2^12) 上「平方（Frobenius）」是线性映射 → 纯 CX（0 T）
- 所以 Itoh-Tsujii 只要「12 次乘法」（平方免费）
- 12 × 81 = 972 CCX

验证：a × a^(-1) = 1（用 Karatsuba 乘法器 + Simulator）
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1')
from gf12_mul import Builder, mul12_into, gf12_mul_ref, POLY12, MASK

import kickmix as km


def gf12_sq_ref(a: int) -> int:
    """平方 = 乘自己"""
    return gf12_mul_ref(a, a)


def frobenius_matrix(power: int):
    """返回「a -> a^(2^power)」的线性映射：12 个 12 bit 掩码（每个输入位对输出的贡献）。"""
    masks = []
    for i in range(12):
        v = 1 << i
        for _ in range(power):
            v = gf12_sq_ref(v)
        masks.append(v)
    return masks


def apply_frobenius(b, src, dst, masks):
    """dst ^= frobenius(src)（纯 CX，0 T）"""
    for i in range(12):
        m = masks[i]
        if m == 0:
            continue
        for j in range(12):
            if (m >> j) & 1:
                b.cx(src[i], dst[j])


def gf12_inv_into(b, a, out):
    """out ^= a^(-1)（Itoh-Tsujii，12 次乘法 + 免费平方）。

    加法链：12 = 2^2 * 3，用「x^(2^k - 1)」的递归：
      g1 = a                       (2^1 - 1)
      g2 = g1^(2^1) * g1           (2^2 - 1)
      g3 = g2^(2^2) * g2           (2^4 - 1)
      g6 = g3^(2^4) * g3           (2^8 - 1)
      g12 = g6^(2^8) * g6          (2^16 - 1) —— 但 12 位只需 2^12
    用 12 = 4+4+4 更省：g4 -> g8 -> g12
    """
    # 用 12 = 4 + 4 + 4 的链：
    # g1 = a                     (2^1-1, 1 乘)
    # g2 = g1^2 * g1             (2^2-1, 1 乘)
    # g4 = g2^(2^2) * g2         (2^4-1, 1 乘)
    # g8 = g4^(2^4) * g4         (2^8-1, 1 乘)
    # g12 = g8^(2^4) * g4        (2^12-1, 1 乘)
    # a^(-1) = a^(2^12-2) = (a^(2^12-1))^2 / a = g12^2 / a = g12^2 * a^(-1) ??? 
    # 更简单：a^(-1) = a^(2^12-2) = a^(2*(2^11-1)) = (a^(2^11-1))^2
    # 所以要用「2^11-1」的链，不是 2^12-1
    # 11 = 1+2+4+4 → g11 = (g8^(2^2) * g2)^(2^1) * g1 之类
    # 为避免出错，用最直接的：a^(2^12-2)，按「平方-乘」的加法链走 11 次平方 + 11 次乘
    masks1 = frobenius_matrix(1)

    # 计算 a^(2^k - 1)：g[k]，用 12 = 1 + 2 + 4 + 5 的分解
    # 直接实现「a^(2^11 - 1)」，然后平方一次得到 a^(2^12 - 2)
    # 2^k - 1 的递归：g[k] = g[k-1]^(2^{?}) ...
    # 用「二进制展开」：a^(2^12-2) = a^(2^12) / a^2 = a / a^2 = a^(-1)
    # 最稳妥的构造：平方-乘，从指数 2^12-2 = 0b111111111110 开始
    # 11 次平方（免费）+ 11 次乘法（每位一次）
    acc = [b.alloc() for _ in range(12)]
    for i in range(12):
        b.cx(a[i], acc[i])            # acc = a
    tmp = [b.alloc() for _ in range(12)]
    sq = [b.alloc() for _ in range(12)]

    # 指数 2^12-2 = 4094 = 0b111111111110
    # 平方-乘：从最高位开始
    bits = [(4094 >> i) & 1 for i in range(11, -1, -1)]
    first = True
    for bit in bits:
        if first:
            first = False
            continue           # acc 已经是 a
        # 平方（免费）：sq = acc^2
        for j in range(12):
            b.cx(acc[j], sq[j]) if False else None
        # Frobenius 是线性映射，用 CX 实现
        # 先清零 sq（此处 sq 初始为 0，用 CX 累加）
        apply_frobenius(b, acc, sq, masks1)
        # acc = sq
        for j in range(12):
            b.cx(sq[j], acc[j])
            b.cx(sq[j], acc[j])   # 两次 = 清零（sq 归 0）
        if bit:
            # acc = acc * a
            mul12_into(b, acc, a, tmp)   # tmp ^= acc * a
            for j in range(12):
                b.cx(tmp[j], acc[j])
                b.cx(tmp[j], acc[j])     # 清零 tmp
    for i in range(12):
        b.cx(acc[i], out[i])
        b.cx(acc[i], acc[i]) if False else None
    b.free(acc); b.free(tmp); b.free(sq)


if __name__ == '__main__':
    import random
    print('=== 求逆真值（经典）===')
    ok = bad = 0
    for a in list(range(1, 50)) + [4095, 0x800, 0xABC, 0x123]:
        inv = None
        for x in range(1, 1 << 12):
            if gf12_mul_ref(a, x) == 1:
                inv = x
                break
        if inv is None:
            bad += 1
        else:
            ok += 1
    print(f'  经典求逆（穷举）：{ok} 个有逆，{bad} 个无逆（0 无逆）')
    print()
    print('=== 电路验证 ===')
    rnd = random.Random(3)
    tests = [rnd.randrange(1, 1 << 12) for _ in range(20)] + [1, 4095, 0x800]
    ok2 = bad2 = 0
    peak = tval = 0
    for a_val in tests:
        b = Builder(24)
        aw = list(range(12)); ow = list(range(12, 24))
        for i in range(12):
            if (a_val >> i) & 1:
                b.ops.append(('XSET', i, 1))
        gf12_inv_into(b, aw, ow)
        lines = []
        for op in b.ops:
            if op[0] == 'XSET':
                lines.append(f'X q{op[1]}')
            elif op[0] == 'CCX':
                lines.append(f'CCX q{op[1]} q{op[2]} q{op[3]}')
            elif op[0] == 'CX':
                lines.append(f'CX q{op[1]} q{op[2]}')
            else:
                lines.append(f'HMR q{op[1]} b0')
        circ = km.Circuit('\n'.join(lines))
        sim = km.Simulator(1); sim.clear_for_shot(); sim.do(circ)
        got = sum((1 if sim.read_within_shot(km.q(12 + i), 0) else 0) << i for i in range(12))
        want = None
        for x in range(1, 1 << 12):
            if gf12_mul_ref(a_val, x) == 1:
                want = x; break
        peak = max(peak, b.peak); tval = circ.operation_statistics().num_toffoli_like
        if got == want: ok2 += 1
        else:
            bad2 += 1
            if bad2 <= 3: print(f'  错: a={a_val:04x} got={got:04x} want={want:04x}')
    print(f'  电路求逆：{ok2}/{len(tests)} 通过，{bad2} 错')
    print(f'  T = {tval}，Q = {peak}')
    print(f'  预期：12 次乘法 × 81 = 972 CCX')
