"""Step 4b（修正）：GF(2^12) 求逆 = a^(2^12-2)，用平方-乘（11 次乘 + 11 次平方）。

平方（Frobenius）是线性映射 → 纯 CX（0 T）
乘法用 mul12_into（81 CCX）
⇒ T = 11 × 81 = 891 CCX

对比 891Q 实测：求逆 ≈ 2,215 T/轮（用 144 CCX 乘法）→ 换 81 CCX 后可降到 891-1247。
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1')
from gf12_mul import Builder, mul12_into, gf12_mul_ref
import kickmix as km


def gf12_sq_ref(a):
    return gf12_mul_ref(a, a)


def frobenius_masks(power):
    masks = []
    for i in range(12):
        v = 1 << i
        for _ in range(power):
            v = gf12_sq_ref(v)
        masks.append(v)
    return masks


MASK1 = frobenius_masks(1)


def frob_into(b, src, dst, masks=MASK1):
    """dst ^= frob(src)（纯 CX）"""
    for i in range(12):
        m = masks[i]
        for j in range(12):
            if (m >> j) & 1:
                b.cx(src[i], dst[j])


def copy_into(b, src, dst):
    for i in range(12):
        b.cx(src[i], dst[i])


def add_into(b, src, dst):
    for i in range(12):
        b.cx(src[i], dst[i])


def gf12_inv_into(b, a, out):
    """out ^= a^(-1)。平方-乘：a^(2^12-2)，指数 4094 = 0b111111111110。"""
    acc = [b.alloc() for _ in range(12)]     # acc = a
    copy_into(b, a, acc)

    sq = [b.alloc() for _ in range(12)]      # 平方的临时
    pr = [b.alloc() for _ in range(12)]      # 乘积的临时

    # 指数 4094 = 111111111110b（12 位）→ 跳过最高位（acc 已经是 a），剩下 11 位
    bits = [(4094 >> i) & 1 for i in range(10, -1, -1)]   # 11 位
    for bit in bits:
        # acc = acc^2（免费，Frobenius）
        frob_into(b, acc, sq)                # sq = acc^2
        add_into(b, sq, acc)                 # acc ^= sq → 现在 acc 是 sin 的两份？
        # 上面两步合起来 = acc = sq（但 acc 先 ^= sq 会错）
        # 修正：先把 acc 清零（用 sq 两次），再 copy
        # 简化为：用 sq 做中转，最后 acc = sq
        # 实际做法：acc_new = sq，所以先清 acc 再 copy
        add_into(b, sq, acc)                 # 再 ^= 一次 → acc 回到原值 ^ sq ^ sq = 原值？
        # ⚠️ 这里逻辑乱了，改用「先清 acc 再 copy」的写法
        pass
    # 上面的写法有 bug，改用下面的干净版本


def gf12_inv_clean(b, a, out):
    """干净版：acc 用「新临时 + swap 指针」的方式更新，避免清零。"""
    acc = [b.alloc() for _ in range(12)]
    copy_into(b, a, acc)

    bits = [(4094 >> i) & 1 for i in range(10, -1, -1)]
    for bit in bits:
        # 平方：新临时 sq，然后 acc 换指向 sq（旧 acc free）
        sq = [b.alloc() for _ in range(12)]
        frob_into(b, acc, sq)
        for w in acc:
            b.free(w)
        acc = sq
        if bit:
            # 乘 a：新临时 pr，然后 acc 换指向 pr
            pr = [b.alloc() for _ in range(12)]
            mul12_into(b, acc, a, pr)
            for w in acc:
                b.free(w)
            acc = pr
    copy_into(b, acc, out)
    for w in acc:
        b.free(w)


if __name__ == '__main__':
    import random
    rnd = random.Random(3)
    tests = [rnd.randrange(1, 1 << 12) for _ in range(20)] + [1, 4095, 0x800, 0xABC]

    # 预计算真值（穷举）
    inv_table = {}
    for a in tests:
        for x in range(1, 1 << 12):
            if gf12_mul_ref(a, x) == 1:
                inv_table[a] = x
                break

    ok = bad = 0
    peak = tval = 0
    for a_val in tests:
        b = Builder(24)
        aw = list(range(12)); ow = list(range(12, 24))
        for i in range(12):
            if (a_val >> i) & 1:
                b.ops.append(('XSET', i, 1))
        gf12_inv_clean(b, aw, ow)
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
        want = inv_table[a_val]
        peak = max(peak, b.peak); tval = circ.operation_statistics().num_toffoli_like
        if got == want:
            ok += 1
        else:
            bad += 1
            if bad <= 3:
                print(f'  错: a={a_val:04x} got={got:04x} want={want:04x}')
    print(f'电路求逆：{ok}/{len(tests)} 通过，{bad} 错')
    print(f'T = {tval}（预期 11 × 81 = 891）')
    print(f'Q = {peak}')
