"""BM 单轮电路（官方原语）：算 discrepancy 并条件更新 σ。

只用来量「一轮多少钱」。参数化窗口宽度 w。
"""
import kickmix as km

F = km.GF2Field(12)


def one_round(w: int = 7, n_syn: int = 70):
    """建一轮 BM：
       d = S_r + Σ_{i=1..w} σ_i S_{r-i}
       coef = d / b               （条件 d≠0）
       σ_{i+m} += coef · prev_i    （条件 d≠0）

    输入寄存器：S(取 w+1 个)、sigma(w+1)、prev(w)、b、m
    """
    b = km.CircuitBuilder()
    S = [b.create_quantum_register(12, f'S{i}') for i in range(w + 1)]
    sig = [b.create_quantum_register(12, f'sig{i}') for i in range(w + 2)]
    prv = [b.create_quantum_register(12, f'prv{i}') for i in range(w)]
    bq = b.create_quantum_register(12, 'b')
    d = b.create_quantum_register(12, 'd')
    coef = b.create_quantum_register(12, 'coef')

    # d ← S_r
    for k in range(12):
        b.cx(S[w][k], d[k])
    # d += Σ σ_i S_{r-i}
    for i in range(1, w + 1):
        b.ixor_gf2_mul(sig[i], S[w - i], target=d, field=F)
    # 标志：d != 0 → 量子位 → HMR 到经典位
    nz_q = b.create_quantum_register(1, 'nzq')[0]
    b.flip_if_greater_than(d, 0, target=nz_q)
    nz = b.alloc_bits(1)
    b.hmr(nz_q, nz)
    # coef ← d / b（条件 nz）
    b.push_condition(nz[0])
    ratio, sc = b.init_gf2_div_with_scaffold(d, bq, field=F)
    for k in range(12):
        b.cx(ratio[k], coef[k])
    b.del_gf2_div_with_scaffold(d, bq, target=ratio, scaffold=sc, field=F)
    b.free(sc + ratio)
    # σ_{i+m} += coef·prev_i（这里 m 固定为 1，作为单轮估算）
    for i in range(w):
        b.ixor_gf2_mul(coef, prv[i], target=sig[i + 1], field=F)
    b.pop_condition()

    c = b.finish_circuit()
    st = c.operation_statistics()
    return st.num_toffoli_like, c.num_qubits


if __name__ == '__main__':
    print(f'{"w":>3}{"T":>9}{"Q":>6}')
    for w in (3, 7, 11):
        T, Q = one_round(w)
        print(f'{w:>3}{T:>9,}{Q:>6}')
    print()
    print('参考电路每轮（222 轮）: 25,790 T')
    print('前沿每轮（70 轮）    : 5,268 T')
    print('我们移植版 BM 的 discrepancy 部分: 1,079 T/轮（docs/334）')
