"""Step 3b：压 Q —— raw 数组「原地 XOR」+ 及时 free。

关键原则：
1. raw[k] 必须先复制到新临时（不能直接引用输入 wire，否则后续 XOR 会改输入）
2. 之后的 XOR 直接 CX 到那个临时（不再开新 wire）
3. raw 用完后（值已复制到 out）→ free

预期：Q 从 157 降到 70-90
"""
import sys, random
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

POLY12 = 0x10EB
MASK = (1 << 12) - 1

def gf_mul_ref(a, b):
    p = 0
    for i in range(12):
        if (b >> i) & 1: p ^= a << i
    for i in range(22, 11, -1):
        if (p >> i) & 1: p ^= POLY12 << (i - 12)
    return p & MASK

class Builder:
    def __init__(self, n_init):
        self.next = n_init; self.ops = []; self.live = []; self.peak = n_init
    def alloc(self):
        if self.live: return self.live.pop()
        w = self.next; self.next += 1
        self.peak = max(self.peak, self.next)
        return w
    def free(self, w):
        self.ops.append(('HMR', w, 0))
        self.live.append(w)
    def ccx(self, c1, c2, t): self.ops.append(('CCX', c1, c2, t))
    def cx(self, c, t): self.ops.append(('CX', c, t))

def build(b, aw, bw, out):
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
        z0 = mul3(x0, y0); z2 = mul3(x1, y1)
        sx = [b.alloc() for _ in range(3)]; sy = [b.alloc() for _ in range(3)]
        for k in range(3):
            b.cx(x0[k], sx[k]); b.cx(x1[k], sx[k])
            b.cx(y0[k], sy[k]); b.cx(y1[k], sy[k])
        z1 = mul3(sx, sy)
        for k in range(5):
            b.cx(z0[k], z1[k]); b.cx(z2[k], z1[k])
        # 组装 res（11 位）—— 直接把 z0/z1/z2 复制进去，然后 free 它们
        res = [b.alloc() for _ in range(11)]
        for k, w in enumerate(z0):
            if k < 11: b.cx(w, res[k])
        for k, w in enumerate(z1):
            if k + 3 < 11: b.cx(w, res[k + 3])
        for k, w in enumerate(z2):
            if k + 6 < 11: b.cx(w, res[k + 6])
        for ws in (z0, z1, z2, sx, sy):
            for w in ws: b.free(w)
        return res

    a0, a1 = aw[:6], aw[6:]
    b0, b1 = bw[:6], bw[6:]
    z0 = mul6(a0, b0); z2 = mul6(a1, b1)
    sa = [b.alloc() for _ in range(6)]; sb = [b.alloc() for _ in range(6)]
    for k in range(6):
        b.cx(a0[k], sa[k]); b.cx(a1[k], sa[k])
        b.cx(b0[k], sb[k]); b.cx(b1[k], sb[k])
    z1 = mul6(sa, sb)
    for k in range(11):
        b.cx(z0[k], z1[k]); b.cx(z2[k], z1[k])

    # raw[0..22]：每个位置一个专用临时（先复制，之后原地 XOR）
    raw = [b.alloc() for _ in range(23)]
    def add_shifted(ws, shift):
        for k, w in enumerate(ws):
            if k + shift < 23:
                b.cx(w, raw[k + shift])       # 直接累加到专用临时（初始 0）
    add_shifted(z0, 0); add_shifted(z1, 6); add_shifted(z2, 12)
    # z0/z1/z2 的值已进 raw，可以 free
    for ws in (z0, z1, z2, sa, sb):
        for w in ws: b.free(w)

    # 模约简：raw[i] (i>=12) 反馈到 raw[i-12+d]，直接原地 XOR（不再开新 wire）
    for i in range(22, 11, -1):
        for d in (7, 6, 5, 3, 1, 0):
            tgt = i - 12 + d
            if tgt < 23:
                b.cx(raw[i], raw[tgt])
    # 输出：低 12 位 → out
    for k in range(12):
        b.cx(raw[k], out[k])
    # raw 全部 free
    for w in raw: b.free(w)

b = Builder(36)
aw = list(range(0, 12)); bw = list(range(12, 24)); out = list(range(24, 36))
build(b, aw, bw, out)
n_ccx = sum(1 for o in b.ops if o[0] == 'CCX')
n_hmr = sum(1 for o in b.ops if o[0] == 'HMR')
print(f'CCX = {n_ccx}（目标 81）')
print(f'HMR = {n_hmr}（0 T）')
print(f'总 op = {len(b.ops)}')
print(f'Q = {b.peak}')

lines = []
for op in b.ops:
    if op[0] == 'CCX': lines.append(f'CCX q{op[1]} q{op[2]} q{op[3]}')
    elif op[0] == 'CX': lines.append(f'CX q{op[1]} q{op[2]}')
    else: lines.append(f'HMR q{op[1]} b0')
circ = km.Circuit('\n'.join(lines))
st = circ.operation_statistics()
print(f'验证: T = {st.num_toffoli_like}, Q = {circ.num_qubits}')

sim = km.Simulator(1)
rnd = random.Random(5)
tests = [(rnd.randrange(1<<12), rnd.randrange(1<<12)) for _ in range(200)]
tests += [(0,0),(4095,4095),(1,1),(0x800,0x800),(0x7FF,0x7FF),(0x40,0x40)]
ok = bad = 0
for a, bv in tests:
    sim.clear_for_shot()
    for i in range(12):
        sim.write_within_shot(km.q(i), 0, (a >> i) & 1)
        sim.write_within_shot(km.q(12 + i), 0, (bv >> i) & 1)
        sim.write_within_shot(km.q(24 + i), 0, 0)
    sim.do(circ)
    got = sum((1 if sim.read_within_shot(km.q(24 + i), 0) else 0) << i for i in range(12))
    want = gf_mul_ref(a, bv)
    if got == want: ok += 1
    else:
        bad += 1
        if bad <= 3: print(f'  错: a={a:04x} b={bv:04x} got={got:04x} want={want:04x}')
print(f'真值: {ok}/{len(tests)} 通过, {bad} 错')
