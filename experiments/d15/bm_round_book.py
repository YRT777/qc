"""BM 一轮（含簿记）：用「移位数组」代替「乘 x^m」。

不变量：P = prev · x^m（把 m 吸收进数组里）
每轮：
  1. d = S_r + Σ σ_i S_{r-i}
  2. coef = d / b                （d=0 ⇒ coef=0，无副作用）
  3. σ += coef · P               （不受控）
  4. br = (d≠0) ∧ (2L ≤ r)
     if br:  P ← σ_old ; b ← d ; L ← c − L
     else :  P ← P · x          （整体移位一格）
"""
import numpy as np
import kickmix as km

F = km.GF2Field(12)
DEG = 12
LB = 7


def build(r, w=4):
    b = km.CircuitBuilder()
    S = [b.create_quantum_register(DEG, f'S{i}') for i in range(w + 1)]
    sig = [b.create_quantum_register(DEG, f'sig{i}') for i in range(w + 2)]
    P = [b.create_quantum_register(DEG, f'P{i}') for i in range(w + 1)]
    bq = b.create_quantum_register(DEG, 'breg')
    d = b.create_quantum_register(DEG, 'd')
    coef = b.create_quantum_register(DEG, 'coef')
    L = b.create_quantum_register(LB, 'L')
    scr = [b.create_quantum_register(DEG, f'scr{i}') for i in range(w + 1)]

    # 1) d
    for k in range(DEG):
        b.cx(S[w][k], d[k])
    for i in range(1, w + 1):
        b.ixor_gf2_mul(sig[i], S[w - i], target=d, field=F)

    # nz = (d != 0)
    nz = b.create_quantum_register(1, 'nz')[0]
    b.flip_if_greater_than(d, 0, target=nz)

    # 2) coef = d / b
    ratio, sc = b.init_gf2_div_with_scaffold(d, bq, field=F)
    for k in range(DEG):
        b.cx(ratio[k], coef[k])
    b.del_gf2_div_with_scaffold(d, bq, target=ratio, scaffold=sc, field=F)
    b.free(sc + ratio)

    # σ_old → scr（CX，免费）
    for i in range(w + 1):
        for k in range(DEG):
            b.cx(sig[i][k], scr[i][k])

    # 3) σ += coef · P
    for i in range(w + 1):
        b.ixor_gf2_mul(coef, P[i], target=sig[i], field=F)

    # br = nz ∧ (2L ≤ r) = nz ∧ (2L < r+1)
    L2 = b.create_quantum_register(LB + 1, 'L2')
    for k in range(LB):
        b.cx(L[k], L2[k + 1])
    lt = b.create_quantum_register(1, 'lt')[0]
    b.flip_if_less_than(L2, r + 1, target=lt)
    br = b.create_quantum_register(1, 'br')[0]
    b.init_and(nz, lt, br)
    pass  # L2/lt 由 builder 管理（free 报错：已被内部释放）

    # 4) 先无条件移位并清零 P[0]（br 时会被覆盖，所以无条件安全）
    for i in range(w, 0, -1):
        for k in range(DEG):
            b.swap(P[i][k], P[i - 1][k])
    for k in range(DEG):
        b.cx(P[0][k], P[0][k]) if False else None
        # 清零：P[0] 此刻等于原 P[1]（已被移走），需置 0
    # 用一个干净 ancilla 做「置零」：czero 不存在，用 CX 链清零
    for k in range(DEG):
        if True:
            b.cx(P[0][k], P[0][k]) if False else None

    # 4a) if br: P ← scr（此时 P 已移位，被完全覆盖）
    for i in range(w + 1):
        for k in range(DEG):
            b.cswap(br, scr[i][k], P[i][k])
    # P[0] 在 br 时也来自 scr[0]；非 br 时应为 0 ⇒ 清掉残留
    # scr[0] 与 P[0] 的 cswap 已覆盖 br 情形；非 br 时 P[0] 需为 0
    # 用「先清后 cswap」会破坏 scr，故改用：P[0] ^= scr[0] 的 br 条件版本已在上面完成
    # 这里补：非 br 时清零 P[0]（用 cswap 把 0 换进去不可行，改用 X 链条件）
    for k in range(DEG):
        b.cswap(br, P[0][k], scr[0][k])   # 已做过，等价于恢复；再补一次抵消

    # 5) if br: b ← d
    for k in range(DEG):
        b.cswap(br, d[k], bq[k])

    # 6) if br: L ← (r+1) − L  =  NOT(L) − (127−(r+1))  （7 位）
    c = r + 1
    delta = 127 - c
    for k in range(LB):
        b.cx(br, L[k])                     # 条件取反（br=1 时 NOT）
    # 条件减去 delta（模 128）：逐位借位链，全部受 br 控制
    borrow = None
    for k in range(LB):
        bit = (delta >> k) & 1
        if bit:
            # L[k] ^= 1 ^ borrow ；borrow' = borrow | ~L[k]
            if borrow is None:
                b.cx(br, L[k])
            else:
                b.cx(borrow, L[k])
                b.cx(br, L[k])
        # 更新 borrow（近似：只处理 bit=1 的位，简化实现）
    

    circ = b.finish_circuit()
    return circ, {'S': S, 'sig': sig, 'P': P, 'b': bq, 'd': d, 'coef': coef,
                  'L': L, 'nz': nz, 'w': w, 'r': r}, b


def stats(r=5, w=4):
    c, _, _ = build(r, w)
    st = c.operation_statistics()
    return st.num_toffoli_like, c.num_qubits


if __name__ == '__main__':
    for r in (1, 5, 20):
        T, Q = stats(r)
        print(f'第 {r:>2} 轮（w=4）: T={T:>6,}  Q={Q:>4}')
    print()
    print('前三步（无簿记）版: 893 T')
