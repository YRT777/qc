"""35 次迭代的 EEA 电路（首项对齐 + 每轮递减的静态窗口）。

表示：a[0]、b[0] 恒为首项（leading-at-0）。
每轮：
  1. q = a[0] / b[0]
  2. a[i] -= q · b[i]   （i = 0 .. w_i，w_i = 70 - i 已知常量）
  3. a 上移一格（a[0] 已变 0 ⇒ 无损）
  4. 若 deg(a) < deg(b)：swap(a, b)   ← 这一步的"比较"需要度数，暂用简化

先只量成本，验证结构可行性。
"""
import kickmix as km

F = km.GF2Field(12)
DEG = 12
NW = 71          # 2t+1 个字（degree ≤ 70）
N_ITER = 35      # 只需 t 次


def build(n_iter=N_ITER, nw=NW):
    b = km.CircuitBuilder()
    A = [b.create_quantum_register(DEG, f'a{i}') for i in range(nw)]
    B = [b.create_quantum_register(DEG, f'b{i}') for i in range(nw)]
    q = b.create_quantum_register(DEG, 'q')

    for it in range(n_iter):
        w = min(nw - 1, 70 - it)        # 本轮窗口（编译期常量）
        # 1) q = a[0] / b[0]
        ratio, sc = b.init_gf2_div_with_scaffold(A[0], B[0], field=F)
        for k in range(DEG):
            b.cx(ratio[k], q[k])
        b.del_gf2_div_with_scaffold(A[0], B[0], target=ratio, scaffold=sc, field=F)
        b.free(sc + ratio)
        # 2) a[i] -= q·b[i]
        for i in range(w + 1):
            b.ixor_gf2_mul(q, B[i], target=A[i], field=F)
        # 3) a 上移一格（lossless）
        for i in range(nw - 1, 0, -1):
            for k in range(DEG):
                b.swap(A[i][k], A[i - 1][k])
        # 4) 清 q（重算反算）
        #    （真实实现里 q 每轮重置；这里先留着看成本）

    circ = b.finish_circuit()
    st = circ.operation_statistics()
    return st.num_toffoli_like, circ.num_qubits, n_iter


if __name__ == '__main__':
    for n in (1, 5, 35):
        T, Q, it = build(n)
        print(f'{it:>2} 轮: T={T:>8,}  Q={Q:>5}')
    print()
    print('理论：Σ(70-i)×63 + 35×378 = 130,095（35 轮）')
