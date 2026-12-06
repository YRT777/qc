"""验两件事：迹公式是否在半个域上系统性错；矩阵逆求坐标是否全对。"""
import sys

sys.path.insert(0, 'data/raw/verifiers/invsqrt')
import kickmix as km

f = km.GF2Field(12)
N = 12
BASIS = [0xa85, 0xdb2, 0x874, 0xb1b, 0xbb1, 0xd3f, 0xf1b, 0x89a, 0xe39, 0xd92, 0xcfb, 0xa06]


def trace(x):
    y = x
    t = 0
    for _ in range(N):
        t ^= y
        y = f.square(y)
    return t


def coords_by_trace(v):
    out = []
    for k, b in enumerate(BASIS, start=1):
        out.append(trace(f.mul(v, f.invert(b))))
    return out


def build_inverse():
    """把基向量排成矩阵，求逆，坐标 = 逆矩阵 × v。"""
    rows = []
    for b in BASIS:
        rows.append([(b >> i) & 1 for i in range(N)])
    # 解 M^T x = v 得到坐标 x：即 x 使 Σ x_k basis_k = v
    # 用高斯消元求逆
    M = [row[:] + [1 if i == j else 0 for j in range(N)] for i, row in enumerate(rows)]
    for col in range(N):
        piv = next(r for r in range(col, N) if M[r][col])
        M[col], M[piv] = M[piv], M[col]
        for r in range(N):
            if r != col and M[r][col]:
                M[r] = [a ^ b for a, b in zip(M[r], M[col])]
    return [row[N:] for row in M]      # 逆矩阵（按行）


def coords_by_inverse(v, Minv):
    bits = [(v >> i) & 1 for i in range(N)]
    out = []
    for k in range(N):
        s = 0
        for i in range(N):
            s ^= Minv[i][k] & bits[i]
        out.append(s)
    return out


def from_coords(c):
    v = 0
    for a, b in zip(c, BASIS):
        if a:
            v ^= b
    return v


if __name__ == '__main__':
    Minv = build_inverse()
    bad_t = bad_i = 0
    for v in range(1 << N):
        if from_coords(coords_by_trace(v)) != v:
            bad_t += 1
        if from_coords(coords_by_inverse(v, Minv)) != v:
            bad_i += 1
    print('迹公式   往返错 %d / 4096' % bad_t)
    print('矩阵逆   往返错 %d / 4096' % bad_i)
