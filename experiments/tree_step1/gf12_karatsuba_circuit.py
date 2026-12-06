"""Step 2b：把 Karatsuba(12) 生成成 kickmix 电路，验证 T=81 + 真值。

wire 规划：
  q0..q11   = a
  q12..q23  = b
  q24..q35  = 输出 c（累加器，初始 0）
  q36..     = 临时

Karatsuba(12)：12 = 6+6，6 = 3+3，3 = 9 AND（schoolbook）
每个 AND 用 1 个 CCX（target = 临时），再 CX 到对应位置。
目标：81 CCX（不是 144）。
"""
import sys, itertools, random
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
    """极简 wire 分配器 + CCX/CX 记录。"""
    def __init__(self, n_init):
        self.next = n_init
        self.ops = []          # ('CCX', c1, c2, t) or ('CX', c, t)
        self.live = []         # 可回收的临时
    def alloc(self):
        if self.live:
            return self.live.pop()
        w = self.next; self.next += 1; return w
    def free(self, w):
        # ⚠️ 不复用：CCX 是 t ^= c1&c2，要求 t=0；
        # 复用前必须清零（HMR），暂不实现 → 先保证正确性
        pass
    def ccx(self, c1, c2, t):
        self.ops.append(('CCX', c1, c2, t))
    def cx(self, c, t):
        self.ops.append(('CX', c, t))

def build_karatsuba(b, aw, bw, out):
    """把 a[aw] * b[bw] 累加进 out（out 是 wire 列表，长度 22，初始 0）。
    返回 AND 数。
    """
    stats = {'and': 0}

    def mul3(x3, y3):
        """3 位 × 3 位（schoolbook，9 AND），返回 6 个 wire 的列表（deg 0..4）。"""
        res = [b.alloc() for _ in range(5)]
        for i in range(3):
            for j in range(3):
                # AND = CCX x_i x_j → tmp, then CX tmp → res[i+j]
                t = b.alloc()
                b.ccx(x3[i], y3[j], t)
                b.cx(t, res[i + j])
                b.free(t)
                stats['and'] += 1
        return res

    def mul6(x6, y6):
        """3+3 Karatsuba，返回 11 个 wire（deg 0..10）。"""
        x0, x1 = x6[:3], x6[3:]
        y0, y1 = y6[:3], y6[3:]
        z0 = mul3(x0, y0)          # deg 0..4
        z2 = mul3(x1, y1)          # deg 0..4
        # sx = x0 + x1, sy = y0 + y1（CX 到临时）
        sx = [b.alloc() for _ in range(3)]
        sy = [b.alloc() for _ in range(3)]
        for k in range(3):
            b.cx(x0[k], sx[k]); b.cx(x1[k], sx[k])
            b.cx(y0[k], sy[k]); b.cx(y1[k], sy[k])
        z1 = mul3(sx, sy)          # deg 0..4
        # z1 ^= z0 ^ z2
        for k in range(5):
            b.cx(z0[k], z1[k]); b.cx(z2[k], z1[k])
        # 组装到 11 位：z0 + z1·y^3 + z2·y^6
        res = [b.alloc() for _ in range(11)]
        for k, w in enumerate(z0):
            if k < 11: b.cx(w, res[k])
        for k, w in enumerate(z1):
            if k + 3 < 11: b.cx(w, res[k + 3])
        for k, w in enumerate(z2):
            if k + 6 < 11: b.cx(w, res[k + 6])
        return res

    a0, a1 = aw[:6], aw[6:]
    b0, b1 = bw[:6], bw[6:]
    z0 = mul6(a0, b0)              # deg 0..10
    z2 = mul6(a1, b1)              # deg 0..10
    sa = [b.alloc() for _ in range(6)]
    sb = [b.alloc() for _ in range(6)]
    for k in range(6):
        b.cx(a0[k], sa[k]); b.cx(a1[k], sa[k])
        b.cx(b0[k], sb[k]); b.cx(b1[k], sb[k])
    z1 = mul6(sa, sb)
    for k in range(11):
        b.cx(z0[k], z1[k]); b.cx(z2[k], z1[k])
    # 原始积（deg 0..22）：z0 + z1·y^6 + z2·y^12
    raw = [None] * 23
    def add_shifted(ws, shift):
        for k, w in enumerate(ws):
            if k + shift < 23:
                if raw[k + shift] is None:
                    raw[k + shift] = w
                else:
                    # 再开一个临时做 XOR，避免改到原 wire
                    t = b.alloc()
                    b.cx(raw[k + shift], t); b.cx(w, t)
                    raw[k + shift] = t
    add_shifted(z0, 0)
    add_shifted(z1, 6)
    add_shifted(z2, 12)
    # 模约简：x^i (i>=12) → x^(i-12)·(x^7+x^3+x+1)
    for i in range(22, 11, -1):
        w = raw[i]
        if w is None: continue
        for (d) in (7, 6, 5, 3, 1, 0):   # 0x10EB = bit 12,7,6,5,3,1,0
            tgt = i - 12 + d
            if tgt < 23:
                if raw[tgt] is None:
                    raw[tgt] = w
                else:
                    t = b.alloc()
                    b.cx(raw[tgt], t); b.cx(w, t)
                    raw[tgt] = t
    # 输出
    for k in range(12):
        if raw[k] is not None:
            b.cx(raw[k], out[k])
    return stats['and']

# ---- 构建 ----
b = Builder(36)
aw = list(range(0, 12))
bw = list(range(12, 24))
out = list(range(24, 36))
n_and = build_karatsuba(b, aw, bw, out)
print(f'AND 数 = {n_and}（目标 81）')
print(f'总 op = {len(b.ops)}（其中 CCX = {sum(1 for o in b.ops if o[0]=="CCX")}，CX = {sum(1 for o in b.ops if o[0]=="CX")}）')
print(f'Q = {b.next}')

lines = []
for op in b.ops:
    if op[0] == 'CCX':
        lines.append(f'CCX q{op[1]} q{op[2]} q{op[3]}')
    else:
        lines.append(f'CX q{op[1]} q{op[2]}')
circ = km.Circuit('\n'.join(lines))
st = circ.operation_statistics()
print(f'验证：T = {st.num_toffoli_like}（目标 81），Q = {circ.num_qubits}')

# ---- 真值 ----
sim = km.Simulator(1)
rnd = random.Random(5)
tests = [(rnd.randrange(1<<12), rnd.randrange(1<<12)) for _ in range(300)]
tests += [(0,0),(0,4095),(4095,4095),(1,1),(1,4095),(4095,1),(0x800,0x800),(0x7FF,0x7FF)]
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
