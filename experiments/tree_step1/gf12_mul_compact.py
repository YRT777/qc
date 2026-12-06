"""紧凑版 GF(2^12) Karatsuba 乘法器：目标压缩额外临时到 ≤ 51。

关键优化（相对 gf12_mul.py）：
1. z0/z2 不返回 res（11 位），而是直接累加进 raw（省 22）
2. z1 只在算的时候占 11 位，算完立即累加进 raw 并释放（省 11）
3. raw 从 23 压到 22（22 位乘积最多 index 21）

峰值估算：raw 22 + z1 11 + sa/sb 12 + mul6 内部 ≈ 50-55
"""
import sys

KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

POLY12 = 0x10EB
MASK = (1 << 12) - 1
FEEDBACK = (7, 6, 5, 3, 1, 0)


def gf12_mul_ref(a, b):
    p = 0
    for i in range(12):
        if (b >> i) & 1:
            p ^= a << i
    for i in range(22, 11, -1):
        if (p >> i) & 1:
            p ^= POLY12 << (i - 12)
    return p & MASK


class Builder:
    def __init__(self, n_init):
        self.next = n_init
        self.ops = []
        self.live = []
        self.peak = n_init

    def alloc(self):
        if self.live:
            return self.live.pop()
        w = self.next
        self.next += 1
        self.peak = max(self.peak, self.next)
        return w

    def free(self, w):
        self.ops.append(('HMR', w, 0))
        self.live.append(w)

    def ccx(self, c1, c2, t):
        self.ops.append(('CCX', c1, c2, t))

    def cx(self, c, t):
        self.ops.append(('CX', c, t))


def mul12_compact(b, a, b_, out):
    """out ^= a*b，紧凑版（z0/z2 直写 raw，z1 算完即累加）。

    返回 peak 额外临时数。
    """
    assert len(a) == 12 and len(b_) == 12 and len(out) == 12

    # raw[0..21]：22 位乘积
    raw = [b.alloc() for _ in range(23)]  # 23（22 位乘积 + z2 的 shift 需要）

    def mul3_into(x3, y3, dst, shift):
        """z = x3*y3 直接累加进 dst[shift..shift+4]"""
        for i in range(3):
            for j in range(3):
                t = b.alloc()
                b.ccx(x3[i], y3[j], t)
                b.cx(t, dst[shift + i + j])
                b.free(t)

    def mul6_into(x6, y6, dst, shift):
        """x6*y6 直接累加进 dst[shift..shift+10]（Karatsuba，不返回 res）"""
        x0, x1 = x6[:3], x6[3:]
        y0, y1 = y6[:3], y6[3:]
        # z0 → dst[shift..shift+4]
        mul3_into(x0, y0, dst, shift + 0)
        # z2 → dst[shift+6..shift+10]
        mul3_into(x1, y1, dst, shift + 6)
        # z1 = (x0+x1)(y0+y1) → 临时 5 位，然后 ^= z0 ^ z2，再累加进 dst
        sx = [b.alloc() for _ in range(3)]
        sy = [b.alloc() for _ in range(3)]
        for k in range(3):
            b.cx(x0[k], sx[k]); b.cx(x1[k], sx[k])
            b.cx(y0[k], sy[k]); b.cx(y1[k], sy[k])
        z1 = [b.alloc() for _ in range(5)]
        for i in range(3):
            for j in range(3):
                t = b.alloc()
                b.ccx(sx[i], sy[j], t)
                b.cx(t, z1[i + j])
                b.free(t)
        # z1 ^= z0 ^ z2（即 ^= dst[shift..] ^ dst[shift+6..]）
        for k in range(5):
            b.cx(dst[shift + k], z1[k])
            b.cx(dst[shift + 6 + k], z1[k])
        # z1 → dst[shift+3..shift+7]
        for k in range(5):
            b.cx(z1[k], dst[shift + 3 + k])
        for w in z1 + sx + sy:
            b.free(w)

    a0, a1 = a[:6], a[6:]
    b0, b1 = b_[:6], b_[6:]

    # z0 = a0*b0 → raw[0..10]
    mul6_into(a0, b0, raw, 0)
    # z2 = a1*b1 → raw[12..22]（但 raw 只到 21，所以 shift+10=22 越界）
    # ⚠️ 22 位乘积最多 index 21，所以 z2 的 shift=12 → 12+10=22 越界 → 需要 raw 23
    # ⇒ 保留 raw 23
    mul6_into(a1, b1, raw, 12)

    # z1 = (a0+a1)(b0+b1) → 需要单独的 11 位？不，直接累加进 raw[6..16]
    # 但 z1 = mul6(sa,sb) 且要 ^= z0 ^ z2 → 而 z0/z2 已在 raw 里
    sa = [b.alloc() for _ in range(6)]
    sb = [b.alloc() for _ in range(6)]
    for k in range(6):
        b.cx(a0[k], sa[k]); b.cx(a1[k], sa[k])
        b.cx(b0[k], sb[k]); b.cx(b1[k], sb[k])
    # 先算 z1 到临时 11 位（因为 mul6_into 直接写 dst，会覆盖 raw 的 z0/z2）
    z1 = [b.alloc() for _ in range(11)]
    mul6_into(sa, sb, z1, 0)
    # z1 ^= z0 ^ z2（raw[0..10] ^ raw[12..21]）
    for k in range(11):
        b.cx(raw[k], z1[k])
        if 12 + k < len(raw):
            b.cx(raw[12 + k], z1[k])
    # z1 → raw[6..16]
    for k in range(11):
        if 6 + k < len(raw):
            b.cx(z1[k], raw[6 + k])
    for w in z1 + sa + sb:
        b.free(w)

    # 模约简（原地）
    for i in range(22, 11, -1):
        for d in FEEDBACK:
            tgt = i - 12 + d
            if tgt < len(raw):
                b.cx(raw[i], raw[tgt])

    # 输出
    for k in range(12):
        b.cx(raw[k], out[k])
    for w in raw:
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


if __name__ == '__main__':
    import random
    ok = bad = 0
    peak = 0
    tcount = 0
    rnd = random.Random(11)
    cases = [(rnd.randrange(1 << 12), rnd.randrange(1 << 12)) for _ in range(60)]
    cases += [(0, 0), (4095, 4095), (1, 1), (0x800, 0x800), (0x40, 0x40), (0xABC, 0x123)]
    for a_v, b_v in cases:
        b = Builder(36)
        aw, bw, ow = list(range(12)), list(range(12, 24)), list(range(24, 36))
        for i in range(12):
            if (a_v >> i) & 1:
                b.ops.append(('XSET', i, 1))
            if (b_v >> i) & 1:
                b.ops.append(('XSET', 12 + i, 1))
        try:
            mul12_compact(b, aw, bw, ow)
            circ = km.Circuit('\n'.join(to_lines(b.ops)))
            sim = km.Simulator(1)
            sim.clear_for_shot()
            sim.do(circ)
            got = sum((1 if sim.read_within_shot(km.q(24 + i), 0) else 0) << i for i in range(12))
            want = gf12_mul_ref(a_v, b_v)
            tcount = circ.operation_statistics().num_toffoli_like
        except Exception as e:
            if bad < 3:
                print(f'  ERR a={a_v:04x} b={b_v:04x}: {str(e)[:70]}')
            bad += 1
            continue
        peak = max(peak, b.peak)
        if got == want:
            ok += 1
        else:
            bad += 1
            if bad <= 3:
                print(f'  错: a={a_v:04x} b={b_v:04x} got={got:04x} want={want:04x}')
    print(f'真值: {ok}/{len(cases)} 通过，{bad} 错')
    print(f'T = {tcount}（目标 81）')
    print(f'Q = {peak}（额外 {peak - 36}，目标额外 ≤ 51）')
