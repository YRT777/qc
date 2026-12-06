"""量「窗口化 EEA 一轮」的成本：多项式除法 + 两个乘减，只在活跃窗口内做。

EEA 状态：(a, b) 两个多项式，各 36 个字 ⇒ 与 syndrome 同尺寸 ⇒ 装得进 Q=890。
一轮 = 1 次多项式除法（q = a/b 的首项）+ 2 次乘减。
"""
import kickmix as km

F = km.GF2Field(12)
DEG = 12


def eea_round(w=7):
    """窗口宽度 w：a[0..w], b[0..w]，做「带窗口的 EEA 一步」"""
    b = km.CircuitBuilder()
    a = [b.create_quantum_register(DEG, f'a{i}') for i in range(w + 1)]
    bb = [b.create_quantum_register(DEG, f'b{i}') for i in range(w + 1)]
    q = b.create_quantum_register(DEG, 'q')

    # 商 q = a_lead / b_lead（1 次除法）
    ratio, sc = b.init_gf2_div_with_scaffold(a[w], bb[w], field=F)
    for k in range(DEG):
        b.cx(ratio[k], q[k])
    b.del_gf2_div_with_scaffold(a[w], bb[w], target=ratio, scaffold=sc, field=F)
    b.free(sc + ratio)

    # a -= q·b（w+1 次受控乘加）
    for i in range(w + 1):
        b.ixor_gf2_mul(q, bb[i], target=a[i], field=F)

    circ = b.finish_circuit()
    st = circ.operation_statistics()
    return st.num_toffoli_like, circ.num_qubits


if __name__ == '__main__':
    print(f'{"窗口 w":>7}{"T/轮":>9}{"Q":>6}{"70 轮总 T":>12}')
    for w in (4, 7, 11, 35):
        T, Q = eea_round(w)
        print(f'{w:>7}{T:>9,}{Q:>6}{T*70:>12,}')
    print()
    print('前沿实测: 368,750 / 70 轮 = 5,268 T/轮')
    print('窗口 w=7 时若 Q=890 ⇒ cost = 890² × T*70')
