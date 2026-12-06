"""Step 2a：先验证 Karatsuba(12) 的「数学」正确，并数 AND 数。

GF(2^12)：f(x) = x^12 + x^7 + x^3 + x + 1（gf_poly = 0x10EB，从 dqi 的 contract 读到）
Karatsuba：12 = 6+6，6 = 3+3，3 = schoolbook(9 AND)
⇒ 理论 AND = 3 × 3 × 9 = 81

注意：Toom-3 需要特征 ≠ 2,3，而 GF(2^m) 特征是 2 → Toom-3 不可用，只能用 Karatsuba。
"""
import random

POLY12 = 0x10EB          # x^12 + x^7 + x^3 + x + 1
MASK = (1 << 12) - 1

def gf_mul_ref(a, b):
    """参考实现：schoolbook + 模约简"""
    p = 0
    for i in range(12):
        if (b >> i) & 1:
            p ^= a << i
    for i in range(22, 11, -1):
        if (p >> i) & 1:
            p ^= POLY12 << (i - 12)
    return p & MASK

def gf_mul_karatsuba(a, b, stats=None):
    """Karatsuba(12)：拆成两个 6 位，各自再用 Karatsuba(6) 拆成 3 位。"""
    if stats is None:
        stats = {'and': 0, 'add': 0}

    # 3 位 schoolbook（叶节点）
    def mul3(x, y):
        # 3x3 = 9 AND
        stats['and'] += 9
        p = 0
        for i in range(3):
            for j in range(3):
                if (x >> i) & 1 and (y >> j) & 1:
                    p ^= 1 << (i + j)
        return p  # 5 位（0..4），未约简

    def mul6(x, y):
        """返回到 11 位（未约简，deg ≤ 10）"""
        x0, x1 = x & 7, (x >> 3) & 7
        y0, y1 = y & 7, (y >> 3) & 7
        z0 = mul3(x0, y0)
        z2 = mul3(x1, y1)
        # (x0+x1)(y0+y1)
        sx = x0 ^ x1; sy = y0 ^ y1
        stats['add'] += 2
        z1 = mul3(sx, sy) ^ z0 ^ z2
        stats['add'] += 2
        # 组装：z0 + z1·y^3 + z2·y^6
        return z0 ^ (z1 << 3) ^ (z2 << 6)

    a0, a1 = a & 0x3F, (a >> 6) & 0x3F
    b0, b1 = b & 0x3F, (b >> 6) & 0x3F
    z0 = mul6(a0, b0)
    z2 = mul6(a1, b1)
    sa = a0 ^ a1; sb = b0 ^ b1
    stats['add'] += 2
    z1 = mul6(sa, sb) ^ z0 ^ z2
    stats['add'] += 2
    # 原始积（deg ≤ 22）
    raw = z0 ^ (z1 << 6) ^ (z2 << 12)
    # 模约简（x^12 = x^7 + x^3 + x + 1）
    p = raw
    for i in range(22, 11, -1):
        if (p >> i) & 1:
            p ^= POLY12 << (i - 12)
    return p & MASK

if __name__ == '__main__':
    # 1) 数学正确性
    rnd = random.Random(11)
    bad = 0
    for _ in range(3000):
        a = rnd.randrange(1 << 12); b = rnd.randrange(1 << 12)
        got = gf_mul_karatsuba(a, b)
        want = gf_mul_ref(a, b)
        if got != want:
            bad += 1
            if bad <= 3:
                print(f'  错: a={a:04x} b={b:04x} got={got:04x} want={want:04x}')
    # 边界
    for a, b in [(0,0),(0,4095),(4095,4095),(1,4095),(4095,1),(1,1),(0x800,0x800),(0x7FF,0x7FF)]:
        got = gf_mul_karatsuba(a, b); want = gf_mul_ref(a, b)
        if got != want:
            bad += 1
            print(f'  边界错: a={a:04x} b={b:04x} got={got:04x} want={want:04x}')
    print(f'数学验证: {"全部通过" if bad==0 else f"{bad} 错"}（3000 随机 + 8 边界）')
    print()
    # 2) AND 计数
    st = {'and': 0, 'add': 0}
    gf_mul_karatsuba(0xABC, 0x123, st)
    print(f'单次乘法的 AND = {st["and"]}（理论 81）')
    print(f'单次乘法的 XOR（CX，免费）= {st["add"]}')
    print()
    print('⇒ 对比：schoolbook 144 AND → Karatsuba 81 AND（省 43.8%）')
