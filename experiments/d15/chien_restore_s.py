"""验证：在 Chien 循环里顺带恢复 syndrome，Toffoli 成本是否为 0。

S_i += e_j · α^{(i+1)j}   —— 常数乘法 ⇒ 线性映射 ⇒ 只用 CX
"""
import kickmix as km

F = km.GF2Field(12)
DEG = 12
N_SYN = 70


def const_mul_matrix(k):
    M = [[0] * DEG for _ in range(DEG)]
    for j in range(DEG):
        prod = F.mul(1 << j, k)
        for i in range(DEG):
            M[i][j] = (prod >> i) & 1
    return M


def emit_const_mul_acc(b, x, acc, k):
    """acc ^= x * k，只用 CX"""
    M = const_mul_matrix(k)
    for i in range(DEG):
        for j in range(DEG):
            if M[i][j]:
                b.cx(x[j], acc[i])


def build(n_pos, n_syn=N_SYN):
    """模拟 Chien 循环：每个位置把 e 累加进全部 syndrome"""
    b = km.CircuitBuilder()
    e = b.create_quantum_register(DEG, 'e')
    S = [b.create_quantum_register(DEG, f'S{i}') for i in range(n_syn)]

    alpha = 2
    pw = [1]
    for _ in range(4094):
        pw.append(F.mul(pw[-1], alpha))

    for j in range(n_pos):
        for i in range(n_syn):
            k = pw[((i + 1) * (j % 4095)) % 4095]
            emit_const_mul_acc(b, e, S[i], k)

    c = b.finish_circuit()
    st = c.operation_statistics()
    return st.num_toffoli_like, c.num_qubits, len(c)


if __name__ == '__main__':
    print(f"{'位置数':>7}{'T':>7}{'Q':>5}{'ops':>12}")
    for n in (1, 4, 16):
        T, Q, ops = build(n)
        print(f'{n:>7}{T:>7}{Q:>5}{ops:>12,}')
    print()
    print('⇒ 若 T=0，说明「顺带恢复 syndrome」在 Toffoli 上免费')
    print(f'⇒ 全量（4095 位置 × {N_SYN} syndrome × 12 CX）≈ {4095*N_SYN*12:,} CX')
