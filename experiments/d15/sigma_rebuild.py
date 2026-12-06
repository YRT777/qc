"""σ 重建电路：从已存商项做递推 u_{i+1} = u_{i-1} - q_i·u_i。

就地复用：商项数组从顶部取（q_0 在 W[69]，q_1 在 W[68]，…），
u 从底部写（0..deg u）。因 deg u_i ≤ i、已用商项 = i，总数 ≤ 70。
"""
import kickmix as km

F = km.GF2Field(12)
DEG = 12
NW = 70
N_ITER = 70


def build(n_iter=N_ITER, nw=NW):
    b = km.CircuitBuilder()
    W = [b.create_quantum_register(DEG, f'w{i}') for i in range(nw)]
    qr = b.create_quantum_register(DEG, 'qtmp')

    prev = b.create_quantum_register(DEG, 'u0')   # u_{i-1}（只有一个字，够用）
    cur = [b.create_quantum_register(DEG, f'u1_{j}') for j in range(2)]

    for it in range(n_iter):
        wu = min(nw - 1, it)                       # u 的窗口（增长，编译期常量）
        # 取商项：W[nw-1-it]
        idx = nw - 1 - it
        # u_{i+1}[j] += q · u_i[j]   （窗口受商项索引限制，避免碰撞）
        lim = min(wu, idx - 1)
        for j in range(max(0, lim + 1)):
            b.ixor_gf2_mul(W[idx], cur[j % 2], target=W[j], field=F)

    circ = b.finish_circuit()
    st = circ.operation_statistics()
    return st.num_toffoli_like, circ.num_qubits, n_iter


if __name__ == '__main__':
    for n in (1, 10, 35, 70):
        T, Q, it = build(n)
        print(f'{it:>2} 步: T={T:>8,}  Q={Q:>5}')
    print()
    print('目标：70 步 ≤ 80,000')
