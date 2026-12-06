"""gf12_mul.py —— 可复用的 GF(2^12) Karatsuba 乘法器（81 CCX）。

接口：
    mul12_into(builder, a, b, out)   → out ^= a * b

约定：
- a, b, out 都是 wire 编号列表（各 12 个）
- out 可以是任意初值（函数做 out ^= a*b，即「乘加」）
- a, b 不被修改（可逆性要求）
- 内部临时在函数返回前全部 HMR 清零并归还（复用）

用法见 __main__ 的自测。
"""
import sys

KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
if KICK not in sys.path:
    sys.path.insert(0, KICK)

POLY12 = 0x1053          # x^12 + x^6 + x^4 + x + 1（官方 km.GF2Field(12) 默认）
MASK = (1 << 12) - 1
FEEDBACK = (6, 4, 1, 0)          # x^12 = x^6 + x^4 + x + 1


def gf12_mul_ref(a: int, b: int) -> int:
    p = 0
    for i in range(12):
        if (b >> i) & 1:
            p ^= a << i
    for i in range(22, 11, -1):
        if (p >> i) & 1:
            p ^= POLY12 << (i - 12)
    return p & MASK


class Builder:
    """极简 wire 分配器（HMR 清零后复用）。"""
    def __init__(self, n_init: int):
        self.next = n_init
        self.ops = []          # ('CCX', c1, c2, t) | ('CX', c, t) | ('HMR', q, bit)
        self.live = []
        self.last_tof = {}
        self.nbits = 0
        self.peak = n_init

    def alloc(self):
        if self.live:
            return self.live.pop()
        w = self.next
        self.next += 1
        self.peak = max(self.peak, self.next)
        return w

    def free(self, w):
        # CCX 要求 t=0，先 HMR 清零（0 T）再复用。
        # 2026-12-06 修：HMR 是 X 基测量，会把 (-1)^{m·c1·c2} 踢回控制位，
        # 必须紧跟一条 CZ c1 c2 if b 才等价于「反算」。不补就是错的（叠加态下）。
        bit = self.nbits
        self.nbits += 1
        self.ops.append(('HMR', w, bit))
        if w in self.last_tof:
            c1, c2 = self.last_tof.pop(w)
            self.ops.append(('CZIF', c1, c2, bit))
        self.live.append(w)

    def ccx(self, c1, c2, t):
        self.ops.append(('CCX', c1, c2, t))
        self.last_tof[t] = (c1, c2)

    def cx(self, c, t):
        self.ops.append(('CX', c, t))


def mul12_into(b, a, b_, out):
    """out ^= a * b（GF(2^12)，81 CCX）。a/b/out 各 12 个 wire。"""
    assert len(a) == 12 and len(b_) == 12 and len(out) == 12

    def mul3(x3, y3):
        res = [b.alloc() for _ in range(5)]
        for i in range(3):
            for j in range(3):
                t = b.alloc()
                b.ccx(x3[i], y3[j], t)
                b.cx(t, res[i + j])
                b.free(t)
        return res

    def mul6(x6, y6):
        x0, x1 = x6[:3], x6[3:]
        y0, y1 = y6[:3], y6[3:]
        z0 = mul3(x0, y0)
        z2 = mul3(x1, y1)
        sx = [b.alloc() for _ in range(3)]
        sy = [b.alloc() for _ in range(3)]
        for k in range(3):
            b.cx(x0[k], sx[k]); b.cx(x1[k], sx[k])
            b.cx(y0[k], sy[k]); b.cx(y1[k], sy[k])
        z1 = mul3(sx, sy)
        for k in range(5):
            b.cx(z0[k], z1[k]); b.cx(z2[k], z1[k])
        res = [b.alloc() for _ in range(11)]
        for k, w in enumerate(z0):
            b.cx(w, res[k])
        for k, w in enumerate(z1):
            if k + 3 < 11:
                b.cx(w, res[k + 3])
        for k, w in enumerate(z2):
            if k + 6 < 11:
                b.cx(w, res[k + 6])
        for ws in (z0, z1, z2, sx, sy):
            for w in ws:
                b.free(w)
        return res

    a0, a1 = a[:6], a[6:]
    b0, b1 = b_[:6], b_[6:]
    z0 = mul6(a0, b0)
    z2 = mul6(a1, b1)
    sa = [b.alloc() for _ in range(6)]
    sb = [b.alloc() for _ in range(6)]
    for k in range(6):
        b.cx(a0[k], sa[k]); b.cx(a1[k], sa[k])
        b.cx(b0[k], sb[k]); b.cx(b1[k], sb[k])
    z1 = mul6(sa, sb)
    for k in range(11):
        b.cx(z0[k], z1[k]); b.cx(z2[k], z1[k])

    raw = [b.alloc() for _ in range(23)]
    for k, w in enumerate(z0):
        b.cx(w, raw[k])
    for k, w in enumerate(z1):
        if k + 6 < 23:
            b.cx(w, raw[k + 6])
    for k, w in enumerate(z2):
        if k + 12 < 23:
            b.cx(w, raw[k + 12])
    for ws in (z0, z1, z2, sa, sb):
        for w in ws:
            b.free(w)

    # 模约简：raw[i] (i>=12) 反馈，原地 XOR
    for i in range(22, 11, -1):
        for d in FEEDBACK:
            tgt = i - 12 + d
            if tgt < 23:
                b.cx(raw[i], raw[tgt])

    # 输出（out 可以有初值 → 这里是 ^=）
    for k in range(12):
        b.cx(raw[k], out[k])
    for w in raw:
        b.free(w)


# ---------------- 自测 ----------------
if __name__ == '__main__':
    import random
    import kickmix as km

    def run(a_val, b_val, out_init):
        b = Builder(36)
        aw, bw, ow = list(range(12)), list(range(12, 24)), list(range(24, 36))
        for i in range(12):
            b.ops.append(('XSET', i, (a_val >> i) & 1))
            b.ops.append(('XSET', 12 + i, (b_val >> i) & 1))
            if out_init >> i & 1:
                b.ops.append(('XSET', 24 + i, 1))
        mul12_into(b, aw, bw, ow)
        lines = []
        for op in b.ops:
            if op[0] == 'XSET':
                if op[2]:
                    lines.append(f'X q{op[1]}')
            elif op[0] == 'CCX':
                lines.append(f'CCX q{op[1]} q{op[2]} q{op[3]}')
            elif op[0] == 'CX':
                lines.append(f'CX q{op[1]} q{op[2]}')
            elif op[0] == 'CZIF':
                lines.append(f'CZ q{op[1]} q{op[2]} if b{op[3]}')
            else:
                lines.append(f'HMR q{op[1]} b0')
        circ = km.Circuit('\n'.join(lines))
        sim = km.Simulator(1)
        sim.clear_for_shot()
        sim.do(circ)
        got = sum((1 if sim.read_within_shot(km.q(24 + i), 0) else 0) << i for i in range(12))
        return got, b.peak, circ.operation_statistics().num_toffoli_like

    rnd = random.Random(7)
    cases = [(rnd.randrange(1 << 12), rnd.randrange(1 << 12), 0) for _ in range(60)]
    cases += [(0, 0, 0), (4095, 4095, 0), (1, 1, 0), (0x800, 0x800, 0), (0x40, 0x40, 0),
              (0xABC, 0x123, 0x5), (0xABC, 0x123, 0xFFF), (0, 0, 0x7FF), (4095, 4095, 4095)]
    ok = bad = 0
    peak = tval = 0
    for a_v, b_v, o_v in cases:
        got, p, t = run(a_v, b_v, o_v)
        want = o_v ^ gf12_mul_ref(a_v, b_v)
        peak, tval = max(peak, p), t
        if got == want:
            ok += 1
        else:
            bad += 1
            if bad <= 3:
                print(f'  错: a={a_v:04x} b={b_v:04x} out0={o_v:04x} got={got:04x} want={want:04x}')
    print(f'接口自测：{ok}/{len(cases)} 通过，{bad} 错（含 out 有初值的乘加 case）')
    print(f'T = {tval}（目标 81），Q = {peak}')
