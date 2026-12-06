"""Step 3a：Karatsuba(12) + wire 复用（HMR 清零）→ 压 Q。

关键：CCX 是 t ^= c1&c2，要求 t=0。所以 free 时必须：
  1. HMR q_t b0（X 基测量 → q_t 重置为 |0>，0 T）
  2. 才能复用

这跟 59 的 GF(2^4) 乘加做法一致（16 AND 只用了 8 个临时）。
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
        self.next = n_init
        self.ops = []
        self.live = []
        self.peak = n_init
    def alloc(self):
        if self.live:
            return self.live.pop()
        w = self.next; self.next += 1
        self.peak = max(self.peak, self.next)
        return w
    def free(self, w):
        # HMR 清零（0 T），然后可复用
        self.ops.append(('HMR', w, 0))   # b0 用来存测量结果（丢弃）
        self.live.append(w)
    def ccx(self, c1, c2, t):
        self.ops.append(('CCX', c1, c2, t))
    def cx(self, c, t):
        self.ops.append(('CX', c, t))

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
        res = [b.alloc() for _ in range(11)]
        for k, w in enumerate(z0):
            if k < 11: b.cx(w, res[k])
        for k, w in enumerate(z1):
            if k + 3 < 11: b.cx(w, res[k + 3])
        for k, w in enumerate(z2):
            if k + 6 < 11: b.cx(w, res[k + 6])
        # 释放中间（z0/z1/z2/sx/sy/x0 的临时）—— 但 z0/z1/z2 已累进 res，可清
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
    raw = [None] * 23
    def add_shifted(ws, shift):
        for k, w in enumerate(ws):
            if k + shift < 23:
                if raw[k + shift] is None: raw[k + shift] = w
                else:
                    t = b.alloc()
                    b.cx(raw[k + shift], t); b.cx(w, t)
                    raw[k + shift] = t
    add_shifted(z0, 0); add_shifted(z1, 6); add_shifted(z2, 12)
    # ⚠️ 不能 free z0/z1/z2：raw 还引用它们（刚才的 CX q76 q76 就是这个 bug）
    for i in range(22, 11, -1):
        w = raw[i]
        if w is None: continue
        for d in (7, 6, 5, 3, 1, 0):
            tgt = i - 12 + d
            if tgt < 23:
                if raw[tgt] is None: raw[tgt] = w
                else:
                    t = b.alloc()
                    b.cx(raw[tgt], t); b.cx(w, t)
                    raw[tgt] = t
    for k in range(12):
        if raw[k] is not None: b.cx(raw[k], out[k])

b = Builder(36)
aw = list(range(0, 12)); bw = list(range(12, 24)); out = list(range(24, 36))
build(b, aw, bw, out)
n_ccx = sum(1 for o in b.ops if o[0] == 'CCX')
n_hmr = sum(1 for o in b.ops if o[0] == 'HMR')
print(f'CCX = {n_ccx}（目标 81）')
print(f'HMR = {n_hmr}（0 T）')
print(f'总 op = {len(b.ops)}')
print(f'Q = {b.peak}（优化前 301）')

lines = []
for op in b.ops:
    if op[0] == 'CCX': lines.append(f'CCX q{op[1]} q{op[2]} q{op[3]}')
    elif op[0] == 'CX': lines.append(f'CX q{op[1]} q{op[2]}')
    else: lines.append(f'HMR q{op[1]} b0')
circ = km.Circuit('\n'.join(lines))
st = circ.operation_statistics()
print(f'验证: T = {st.num_toffoli_like}, Q = {circ.num_qubits}')

# 真值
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
