"""精确 debug Karatsuba(12) 电路：三步隔离。

Step A: a,b < 2^6（a1=b1=0 → z2=0，z1=0，无模约简）→ 只验 mul6
Step B: a=0x40, b=1（a1=1, b1=0）→ 验 z1 的移位 y^6
Step C: a=0x40, b=0x40（z2 非零）→ 验 z2 的移位 y^12 + 模约简
"""
import sys
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)

POLY12 = 0x10EB
MASK = (1 << 12) - 1

def gf_mul_ref(a, b):
    p = 0
    for i in range(12):
        if (b >> i) & 1: p ^= a << i
    for i in range(22, 11, -1):
        if (p >> i) & 1: p ^= POLY12 << (i - 12)
    return p & MASK

def poly_mul_noreduce(a, b):
    """多项式乘法（GF(2) 上，不约简）→ 最多 22 位"""
    p = 0
    for i in range(12):
        if (b >> i) & 1: p ^= a << i
    return p

class Sim:
    def __init__(self, n):
        self.v = [0] * (n + 600)
        self.next = n
    def alloc(self):
        w = self.next; self.next += 1; return w
    def ccx(self, c1, c2, t): self.v[t] ^= self.v[c1] & self.v[c2]
    def cx(self, c, t): self.v[t] ^= self.v[c]

def build_sim(a, b):
    sim = Sim(36)
    for i in range(12):
        sim.v[i] = (a >> i) & 1
        sim.v[12 + i] = (b >> i) & 1
    aw = list(range(12)); bw = list(range(12, 24)); out = list(range(24, 36))

    def mul3(x3, y3):
        res = [sim.alloc() for _ in range(5)]
        for i in range(3):
            for j in range(3):
                t = sim.alloc()
                sim.ccx(x3[i], y3[j], t)
                sim.cx(t, res[i + j])
        return res
    def mul6(x6, y6):
        x0, x1 = x6[:3], x6[3:]
        y0, y1 = y6[:3], y6[3:]
        z0 = mul3(x0, y0); z2 = mul3(x1, y1)
        sx = [sim.alloc() for _ in range(3)]; sy = [sim.alloc() for _ in range(3)]
        for k in range(3):
            sim.cx(x0[k], sx[k]); sim.cx(x1[k], sx[k])
            sim.cx(y0[k], sy[k]); sim.cx(y1[k], sy[k])
        z1 = mul3(sx, sy)
        for k in range(5):
            sim.cx(z0[k], z1[k]); sim.cx(z2[k], z1[k])
        res = [sim.alloc() for _ in range(11)]
        for k, w in enumerate(z0):
            if k < 11: sim.cx(w, res[k])
        for k, w in enumerate(z1):
            if k + 3 < 11: sim.cx(w, res[k + 3])
        for k, w in enumerate(z2):
            if k + 6 < 11: sim.cx(w, res[k + 6])
        return res

    a0, a1 = aw[:6], aw[6:]
    b0, b1 = bw[:6], bw[6:]
    z0 = mul6(a0, b0); z2 = mul6(a1, b1)
    sa = [sim.alloc() for _ in range(6)]; sb = [sim.alloc() for _ in range(6)]
    for k in range(6):
        sim.cx(a0[k], sa[k]); sim.cx(a1[k], sa[k])
        sim.cx(b0[k], sb[k]); sim.cx(b1[k], sb[k])
    z1 = mul6(sa, sb)
    for k in range(11):
        sim.cx(z0[k], z1[k]); sim.cx(z2[k], z1[k])

    raw = [None] * 23
    def add_shifted(ws, shift):
        for k, w in enumerate(ws):
            if k + shift < 23:
                if raw[k + shift] is None: raw[k + shift] = w
                else:
                    t = sim.alloc()
                    sim.cx(raw[k + shift], t); sim.cx(w, t)
                    raw[k + shift] = t
    add_shifted(z0, 0); add_shifted(z1, 6); add_shifted(z2, 12)

    raw_val_before = sum((sim.v[w] << k) for k, w in enumerate(raw) if w is not None)

    for i in range(22, 11, -1):
        w = raw[i]
        if w is None: continue
        for d in (7, 3, 1, 0):
            tgt = i - 12 + d
            if tgt < 23:
                if raw[tgt] is None: raw[tgt] = w
                else:
                    t = sim.alloc()
                    sim.cx(raw[tgt], t); sim.cx(w, t)
                    raw[tgt] = t
    for k in range(12):
        if raw[k] is not None: sim.cx(raw[k], out[k])
    got = sum(sim.v[24 + i] << i for i in range(12))
    return got, raw_val_before

print('=== Step A: a,b < 2^6（验证 mul6，无 z2、无约简）===')
for a, b in [(0x3f, 0x3f), (0x15, 0x2b), (0x2a, 0x11), (0x3f, 0x01)]:
    got, rawv = build_sim(a, b)
    want = poly_mul_noreduce(a, b)   # a,b<2^6 → deg ≤ 10
    print(f'  {a:02x}*{b:02x}: got={got:04x} raw={rawv:06x} want(poly)={want:04x}  {"OK" if got==want else "✗"}')

print()
print('=== Step B: a=0x40, b=1（z1 移位 y^6）===')
for a, b in [(0x40, 1), (0x40, 0x3f), (0x3f, 0x40)]:
    got, rawv = build_sim(a, b)
    want = poly_mul_noreduce(a, b)
    print(f'  {a:04x}*{b:04x}: got={got:04x} raw={rawv:06x} want(poly)={want:04x}  {"OK" if got==want else "✗"}')

print()
print('=== Step C: 触发 z2 和模约简 ===')
for a, b in [(0x40, 0x40), (0x800, 2), (0xfff, 0xfff), (0x82c, 0xb79)]:
    got, rawv = build_sim(a, b)
    want = gf_mul_ref(a, b)
    want_raw = poly_mul_noreduce(a, b)
    print(f'  {a:04x}*{b:04x}: got={got:04x} raw={rawv:06x}  poly={want_raw:06x}  want(mod)={want:04x}  {"OK" if got==want else "✗"}')
    if got != want:
        print(f'      raw ^ poly = {rawv ^ want_raw:06x}  ← 非零说明 raw 组错了（不是约简问题）')
