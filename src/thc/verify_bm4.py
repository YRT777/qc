"""bm4 的 4 轮对拍：模拟电路 vs 古典 BM（GF(2^4)，4 个 syndrome）。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src/thc')
import numpy as np
import kickmix as km
import bm4_v9 as V9

PRIM = 0b10011


def gm(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        b >>= 1
        a <<= 1
        if a & 0x10:
            a ^= PRIM
    return r & 0xF


def ginv(v):
    if v == 0:
        return 0
    r = 1
    for _ in range(14):
        r = gm(r, v)
    return r


def bm_classic(syn, n_rounds):
    """GF(2^4) 古典 BM：返回 4 轮后的 C"""
    C = [1, 0, 0, 0]
    B = [1, 0, 0, 0]
    L = 0
    m = 1
    b = 1
    for r in range(n_rounds):
        d = syn[r]
        for i in range(1, min(L, 3) + 1):
            d ^= gm(C[i], syn[r - i])
        if d == 0:
            m += 1
        else:
            coef = gm(d, ginv(b))
            Cn = C[:]
            for j in range(4):
                if j + m < 4:
                    Cn[j + m] ^= gm(coef, B[j])
            if 2 * L <= r:
                L = r + 1 - L
                B = C[:]
                b = d
                m = 1
            else:
                m += 1
            C = Cn
    return C, L, m, b


def main():
    L = V9.build_v7()
    circ = km.Circuit('\n'.join(L))
    print(f'电路: T={circ.operation_statistics().num_toffoli_like}, Q={circ.num_qubits}')

    # 寄存器索引（来自 bm4_v9 的布局）
    S = [[16 * 0 + 0 + 4 * i + j for j in range(4)] for i in range(4)]
    # bm4_v9 里 S 用 q0..q15
    S = [[4 * i + j for j in range(4)] for i in range(4)]
    C = [[16 + 4 * k + j for j in range(4)] for k in range(4)]

    rng = np.random.default_rng(4)
    ok = 0
    trials = 8
    for t in range(trials):
        syn = [int(rng.integers(0, 16)) for _ in range(4)]
        Cexp, Lex, mex, bex = bm_classic(syn, 4)

        sim = km.Simulator(batch_size=1, debug_print=False, seed=1 + t)
        sim.use_same_registers_as(circ)
        wires, vals = [], []
        for i in range(4):
            for j in range(4):
                wires.append(km.q(S[i][j])); vals.append(bool((syn[i] >> j) & 1))
        sim.write_across_shots(km.array(wires), np.array([vals]).T)
        sim.do(circ)

        got = []
        for k in range(4):
            v = 0
            for j in range(4):
                v |= int(np.asarray(sim.read_across_shots(km.q(C[k][j])))[0]) << j
            got.append(v)
        if got == Cexp:
            ok += 1
        elif t < 3:
            print(f'  案例{t}: syn={syn} got={got} exp={Cexp}')
    print(f'4 轮 C 正确: {ok}/{trials}')


if __name__ == '__main__':
    main()
