"""验 ONB 的 AND 数：type-I 正规基，长度 13 的循环卷积模型。

预测（对方给的）：独立 AND 数 = n(n+1)/2 = 78（n=12）。
做法：先验证模型确实算出正确的 GF(2^12) 乘法，再数独立 AND。
"""
import itertools
import sys

sys.path.insert(0, 'data/raw/verifiers/invsqrt')
import kickmix as km

f = km.GF2Field(12)
N = 12


def build_onb_basis():
    """找 type-I ONB：β 取 13 次本原单位根，基 β^1..β^12。"""
    # GF(2^12) 里找阶为 13 的元素：g 是本原元，β = g^((2^12-1)/13)
    g = f.primitive_element
    beta = f.pow(g, (4095 // 13))
    assert f.pow(beta, 13) == 1, 'β 的阶不是 13'
    basis = [f.pow(beta, k) for k in range(1, N + 1)]
    return beta, basis


def to_onb_coords(v, basis):
    """把域元素 v 写成 Σ a_k β^k（k=1..12），返回 12 位坐标。"""
    # 正规基下坐标由迹求得：a_k = Tr(v · β^{-k})
    coords = []
    for k in range(1, N + 1):
        b_inv = f.invert(basis[k - 1])
        tr = 0
        x = f.mul(v, b_inv)
        y = x
        for _ in range(N):
            tr ^= y
            y = f.square(y)
        coords.append(tr)
    return coords


def from_onb_coords(coords, basis):
    v = 0
    for a, b in zip(coords, basis):
        if a:
            v ^= b
    return v


def onb_mul_coords(a, b):
    """length-13 循环卷积 + 折叠 β^0 = Σ_{k=1..12} β^k。"""
    A = [0] + list(a)
    B = [0] + list(b)
    c = [0] * 13
    for i in range(1, 13):
        if not A[i]:
            continue
        for j in range(1, 13):
            if B[j]:
                c[(i + j) % 13] ^= A[i] & B[j]
    # 折叠：β^0 的系数摊到其余 12 位
    return [c[k] ^ c[0] for k in range(1, 13)]


if __name__ == '__main__':
    beta, basis = build_onb_basis()
    print('β 的阶 = 13 ✓')

    import random
    random.seed(3)
    bad = 0
    for _ in range(20):
        x = random.randrange(1, 1 << 12)
        y = random.randrange(1, 1 << 12)
        ax = to_onb_coords(x, basis)
        ay = to_onb_coords(y, basis)
        cz = onb_mul_coords(ax, ay)
        got = from_onb_coords(cz, basis)
        want = f.mul(x, y)
        if got != want:
            bad += 1
            if bad <= 2:
                print('  错: %04x × %04x  得 %04x 应为 %04x' % (x, y, got, want))
    print('真值对拍 20 组，错 %d 组' % bad)

    # 数独立 AND：对角 12 个 + 无序对称对 C(12,2)=66 个
    ands = N + N * (N - 1) // 2
    print('独立 AND（对称积模型）= %d + %d = %d' % (N, N * (N - 1) // 2, ands))
