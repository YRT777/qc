"""debug：用 a=1,b=1 和 a=0x082c,b=0x0b79 逐步对比 Karatsuba 电路 vs 参考。

思路：把电路的「每一步」用 Python 模拟（wire → 值），和「数学期望」对比。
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

# 纯 Python 模拟同一套 wire 逻辑（不打电路），验证逻辑本身
class Sim:
    def __init__(self, n):
        self.v = [0] * (n + 400)
        self.next = n
        self.ops = []
    def alloc(self):
        w = self.next; self.next += 1; return w
    def free(self, w): pass
    def ccx(self, c1, c2, t):
        self.v[t] ^= self.v[c1] & self.v[c2]
        self.ops.append(('CCX', c1, c2, t))
    def cx(self, c, t):
        self.v[t] ^= self.v[c]
        self.ops.append(('CX', c, t))

def build(sim, aw, bw, out):
    def mul3(x3, y3):
        res = [sim.alloc() for _ in range(5)]
        for i in range(3):
            for j in range(3):
                t = sim.alloc()
                sim.ccx(x3[i], y3[j], t)
                sim.cx(t, res[i + j])
                sim.free(t)
        return res
    def mul6(x6, y6):
        x0, x1 = x6[:3], x6[3:]
        y0, y1 = y6[:3], y6[3:]
        z0 = mul3(x0, y0)
        z2 = mul3(x1, y1)
        sx = [sim.alloc() for _ in range(3)]
        sy = [sim.alloc() for _ in range(3)]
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
    z0 = mul6(a0, b0)
    z2 = mul6(a1, b1)
    sa = [sim.alloc() for _ in range(6)]
    sb = [sim.alloc() for _ in range(6)]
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

def test(a, b, quiet=True):
    sim = Sim(36)
    for i in range(12):
        sim.v[i] = (a >> i) & 1
        sim.v[12 + i] = (b >> i) & 1
    build(sim, list(range(12)), list(range(12, 24)), list(range(24, 36)))
    got = sum(sim.v[24 + i] << i for i in range(12))
    want = gf_mul_ref(a, b)
    return got, want

for a, b in [(1,1),(1,2),(2,1),(3,3),(0x082c,0x0b79),(0xFFF,0xFFF)]:
    got, want = test(a, b)
    print(f'a={a:04x} b={b:04x}: got={got:04x} want={want:04x}  {"OK" if got==want else "✗"}')

# 单独测 mul6：把 a0*b0 的 11 位结果和参考对比
print()
print('=== 单独测 mul6（a0,b0 各 6 位）===')
def test_mul6(x, y):
    sim = Sim(12)
    for i in range(6):
        sim.v[i] = (x >> i) & 1
        sim.v[6 + i] = (y >> i) & 1
    out = [sim.alloc() for _ in range(11)]
    # 手动内联 mul6
    def mul3(x3, y3):
        res = [sim.alloc() for _ in range(5)]
        for i in range(3):
            for j in range(3):
                t = sim.alloc()
                sim.ccx(x3[i], y3[j], t); sim.cx(t, res[i + j])
        return res
    x0, x1 = list(range(3)), list(range(3, 6))
    y0, y1 = list(range(6, 9)), list(range(9, 12))
    z0 = mul3(x0, y0); z2 = mul3(x1, y1)
    sx = [sim.alloc() for _ in range(3)]; sy = [sim.alloc() for _ in range(3)]
    for k in range(3):
        sim.cx(x0[k], sx[k]); sim.cx(x1[k], sx[k])
        sim.cx(y0[k], sy[k]); sim.cx(y1[k], sy[k])
    z1 = mul3(sx, sy)
    for k in range(5):
        sim.cx(z0[k], z1[k]); sim.cx(z2[k], z1[k])
    for k, w in enumerate(z0): sim.cx(w, out[k])
    for k, w in enumerate(z1): sim.cx(w, out[k + 3])
    for k, w in enumerate(z2): sim.cx(w, out[k + 6])
    got = sum(sim.v[out[k]] << k for k in range(11))
    want = x * y   # 6×6 → 11 位，无约简
    return got, want

for x, y in [(1,1),(3,3),(0x3F,0x3F),(0x15,0x2B),(0b111111,0b000001)]:
    got, want = test_mul6(x, y)
    print(f'  {x:02x}*{y:02x}: got={got:03x} want={want:03x}  {"OK" if got==want else "✗"}')
