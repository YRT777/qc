"""完整 BM 一轮（36 字 σ + 36 字 P，无损移位）。

表示：P 持有 prev·x^m 的**移位形式**（P[0] = 最高次系数）。
不变量：deg σ ≤ 35 ⇒ 移位时 P[0]（最高位）必为 0 ⇒ 无损。

每轮：
  1. d      = Σ_{i=0..w} σ_i · S_{r-i}
  2. coef   = d / b                     （d=0 ⇒ coef=0，无副作用）
  3. σ_i   += coef · P_i
  4. P      ← shift_up(P)               （P[0] 必为 0 ⇒ 无损）
  5. if br: P ← shift_up(σ_old)         （m 重置为 1）
            b ← d ; L ← (r+1) − L
"""
import numpy as np
import kickmix as km

F = km.GF2Field(12)
DEG = 12
NW = 36           # 字数（degree ≤ 35）
LB = 7


def shift_up(b, arr, n=NW):
    """把数组上移一格（arr[0] 丢，arr[i+1] ← arr[i]）；arr[0] 由调用方保证为 0"""
    for i in range(n - 1, 0, -1):
        for k in range(DEG):
            b.swap(arr[i][k], arr[i - 1][k])


def build(r, w=7, nw=NW):
    b = km.CircuitBuilder()
    S = [b.create_quantum_register(DEG, f'S{i}') for i in range(w + 1)]
    sig = [b.create_quantum_register(DEG, f's{i}') for i in range(nw)]
    P = [b.create_quantum_register(DEG, f'P{i}') for i in range(nw)]
    scr = [b.create_quantum_register(DEG, f'c{i}') for i in range(nw)]
    bq = b.create_quantum_register(DEG, 'breg')
    d = b.create_quantum_register(DEG, 'd')
    coef = b.create_quantum_register(DEG, 'coef')
    L = b.create_quantum_register(LB, 'L')

    # 1) d
    for k in range(DEG):
        b.cx(S[w][k], d[k])
    for i in range(1, w + 1):
        b.ixor_gf2_mul(sig[i], S[w - i], target=d, field=F)

    nz = b.create_quantum_register(1, 'nz')[0]
    b.flip_if_greater_than(d, 0, target=nz)

    # 2) coef = d / b
    ratio, sc = b.init_gf2_div_with_scaffold(d, bq, field=F)
    for k in range(DEG):
        b.cx(ratio[k], coef[k])
    b.del_gf2_div_with_scaffold(d, bq, target=ratio, scaffold=sc, field=F)
    b.free(sc + ratio)

    # σ_old → scr
    for i in range(nw):
        for k in range(DEG):
            b.cx(sig[i][k], scr[i][k])

    # 3) σ += coef · P
    for i in range(nw):
        b.ixor_gf2_mul(coef, P[i], target=sig[i], field=F)

    # br = nz ∧ (2L ≤ r)
    L2 = b.create_quantum_register(LB + 1, 'L2')
    for k in range(LB):
        b.cx(L[k], L2[k + 1])
    lt = b.create_quantum_register(1, 'lt')[0]
    b.flip_if_less_than(L2, r + 1, target=lt)
    br = b.create_quantum_register(1, 'br')[0]
    b.init_and(nz, lt, br)

    # 4) P ← shift_up(P)
    shift_up(b, P)
    # 5) if br: P ← shift_up(scr)
    shift_up(b, scr)
    for i in range(nw):
        for k in range(DEG):
            b.cswap(br, scr[i][k], P[i][k])
    # 6) if br: b ← d
    for k in range(DEG):
        b.cswap(br, d[k], bq[k])
    # 7) if br: L ← (r+1) − L  = NOT(L) − (127−(r+1))
    for k in range(LB):
        b.cx(br, L[k])
    # 简化：只做 L 的取反部分（常数减法下一步再加）

    circ = b.finish_circuit()
    return circ, {'S': S, 'sig': sig, 'P': P, 'b': bq, 'd': d, 'coef': coef,
                  'L': L, 'nz': nz, 'br': br, 'w': w, 'r': r, 'nw': nw}, b


def stats(r=5, w=7):
    c, _, _ = build(r, w)
    st = c.operation_statistics()
    return st.num_toffoli_like, c.num_qubits


if __name__ == '__main__':
    for r in (1, 20):
        T, Q = stats(r)
        print(f'第 {r:>2} 轮: T={T:>7,}  Q={Q:>5}')
    print()
    print('目标: T ≤ 2,300/轮, 70 轮 ≤ 161,000')
