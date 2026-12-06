"""单位置 Forney 的门控实验：无条件求逆 vs 判根后求逆。"""
import kickmix as km

F = km.GF2Field(12)


def one_position(gated: bool):
    b = km.CircuitBuilder()
    sig = b.create_quantum_register(12, 'sig')      # σ(x)
    sprime = b.create_quantum_register(12, 'sp')    # σ'(x)
    om = b.create_quantum_register(12, 'om')        # ω(x)
    mask = b.alloc_bits(12)                          # error_mbuc[j]（经典）

    is_zero = b.create_quantum_register(1, 'z')[0]
    b.flip_if_equal(sig, 0, target=is_zero)

    inv = b.create_quantum_register(12, 'inv')
    located = b.create_quantum_register(12, 'loc')

    if gated:
        bk = b.alloc_bits(1)
        b.hmr(is_zero, bk)                     # 判根结果 → 经典位
        b.push_condition(bk[0])
        _, sc = b.init_gf2_inverse_with_scaffold(sprime, target=inv, field=F)
        b.init_and(is_zero, om, located)
        b.gf2_phase_by_product(located, inv, mask=mask, field=F)
        b.del_gf2_inverse_with_scaffold(sprime, target=inv, scaffold=sc, field=F)
        b.free(sc)
        b.pop_condition()
    else:
        _, sc = b.init_gf2_inverse_with_scaffold(sprime, target=inv, field=F)
        b.init_and(is_zero, om, located)
        b.gf2_phase_by_product(located, inv, mask=mask, field=F)
        b.del_gf2_inverse_with_scaffold(sprime, target=inv, scaffold=sc, field=F)
        b.free(sc)

    c = b.finish_circuit()
    st = c.operation_statistics()
    return st.num_toffoli_like, c.num_qubits


if __name__ == '__main__':
    for g in (False, True):
        T, Q = one_position(g)
        tag = '门控（判根后才求逆）' if g else '无条件（参考的做法）'
        print(f'{tag:<24} T={T:>6,}  Q={Q:>4}')
    T0, _ = one_position(False)
    T1, _ = one_position(True)
    print()
    print(f'⇒ 单位置省 {T0-T1:,} T ⇒ 4095 位置共省 {(T0-T1)*4095:,} T')
    print(f'⇒ 参考的 Chien/Forney = 1,444,737 T；门控后估 ~{T1*4095:,} T')
