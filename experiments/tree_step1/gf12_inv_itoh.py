"""Step 6：Itoh-Tsujii 求逆（5 次乘法，405 T，省 50%）。

a^(-1) = (a^(2^11-1))^2
2^11-1 = 2047，加法链 1→2→4→8→10→11：
  A1  = a
  A2  = A1^(2^1) * A1
  A4  = A2^(2^2) * A2
  A8  = A4^(2^4) * A4
  A10 = A8^(2^2) * A2
  A11 = A10^(2^1) * A1
  res = A11^(2^1)           （平方，免费）

⇒ 5 次乘法 = 5 × 81 = 405 T（对比平方-乘的 810 T）
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1')
from gf12_mul import Builder, mul12_into, gf12_mul_ref
import kickmix as km


def gf12_sq(a):
    return gf12_mul_ref(a, a)


def frob_masks(power):
    m = []
    for i in range(12):
        v = 1 << i
        for _ in range(power):
            v = gf12_sq(v)
        m.append(v)
    return m


CACHE = {p: frob_masks(p) for p in (1, 2, 4)}


def frob_into(b, src, dst, power):
    """dst ^= frob^power(src)（纯 CX，0 T）"""
    masks = CACHE[power]
    for i in range(12):
        m = masks[i]
        for j in range(12):
            if (m >> j) & 1:
                b.cx(src[i], dst[j])


def copy_into(b, src, dst):
    for i in range(12):
        b.cx(src[i], dst[i])


def gf12_inv_itoh(b, a, out):
    """out ^= a^(-1)，Itoh-Tsujii（5 次乘）。"""
    # A1 = a
    A1 = [b.alloc() for _ in range(12)]
    copy_into(b, a, A1)

    def chain(x, power, y):
        """返回 (x^(2^power) * y) 的新 wire（power 是 1/2/4）"""
        sq = [b.alloc() for _ in range(12)]
        frob_into(b, x, sq, power)
        prod = [b.alloc() for _ in range(12)]
        mul12_into(b, sq, y, prod)      # 1 乘（81 T）
        for w in sq:
            b.free(w)
        return prod

    A2 = chain(A1, 1, A1)       # A2 = A1^2 * A1
    A4 = chain(A2, 2, A2)       # A4 = A2^4 * A2
    A8 = chain(A4, 4, A4)       # A8 = A4^16 * A4
    A10 = chain(A8, 2, A2)      # A10 = A8^4 * A2
    A11 = chain(A10, 1, A1)     # A11 = A10^2 * A1

    # res = A11^2（Frobenius，免费）
    frob_into(b, A11, out, 1)

    for ws in (A1, A2, A4, A8, A10, A11):
        for w in ws:
            b.free(w)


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


def test(a_val):
    b = Builder(24)
    aw = list(range(12))
    ow = list(range(12, 24))
    for i in range(12):
        if (a_val >> i) & 1:
            b.ops.append(('XSET', i, 1))
    gf12_inv_itoh(b, aw, ow)
    circ = km.Circuit('\n'.join(to_lines(b.ops)))
    sim = km.Simulator(1); sim.clear_for_shot(); sim.do(circ)
    got = sum((1 if sim.read_within_shot(km.q(12 + i), 0) else 0) << i for i in range(12))
    # 真值
    want = None
    for x in range(1, 1 << 12):
        if gf12_mul_ref(a_val, x) == 1:
            want = x
            break
    t = circ.operation_statistics().num_toffoli_like
    return got, want, t


if __name__ == '__main__':
    import random
    print('=== Itoh-Tsujii 求逆验证 ===')
    print('  a      期望    电路    T   判定')
    print('-' * 40)
    rnd = random.Random(4)
    cases = [1, 2, 3, 4095, 0x800, 0xABC, 0x123]
    cases += [rnd.randrange(1, 4096) for _ in range(20)]
    allok = True
    tval = 0
    for a in cases:
        got, want, t = test(a)
        ok = got == want
        allok &= ok
        tval = t
        if not ok or len(cases) <= 10:
            print(f'  {a:04x}  {want:04x}  {got:04x}  {t:>4}   {"✓" if ok else "✗"}')
    print()
    print(f'⇒ {len(cases)} 个 case：{"全部通过" if allok else "有错"}，T = {tval}（预期 405）')
    print(f'  ⇒ 省 {(1-tval/810)*100:.0f}%（对比平方-乘的 810）')
