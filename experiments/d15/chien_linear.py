"""用线性映射（CX）实现「乘经典常数」，验证 Chien 求值可以 0 Toffoli。

原理：GF(2^m) 中乘固定常数 k 是 GF(2)-线性映射 ⇒ 12×12 的 0/1 矩阵 ⇒ 只需 CX。
"""
import numpy as np
import kickmix as km

F = km.GF2Field(12)


def const_mul_matrix(k):
    """返回 12×12 矩阵 M，使 (x*k) 的第 i 位 = XOR_j M[i][j] * x 的第 j 位"""
    M = [[0] * 12 for _ in range(12)]
    for j in range(12):
        prod = F.mul(1 << j, k)          # 基向量 e_j 乘 k
        for i in range(12):
            M[i][j] = (prod >> i) & 1
    return M


def emit_const_mul(b, x, out, k):
    """out ^= x * k，只用 CX"""
    M = const_mul_matrix(k)
    for i in range(12):
        for j in range(12):
            if M[i][j]:
                b.cx(x[j], out[i])


def chien_eval(n_pos, w):
    """对 n_pos 个位置、w+1 个系数求值，全部用线性映射（乘 α^{-i}）"""
    b = km.CircuitBuilder()
    sig = [b.create_quantum_register(12, f's{i}') for i in range(w + 1)]
    acc = b.create_quantum_register(12, 'acc')
    term = b.create_quantum_register(12, 'term')

    # α 的逆
    alpha_inv = F.invert(2)
    # 预计算 α^{-i}
    pow_inv = [1]
    for _ in range(w):
        pow_inv.append(F.mul(pow_inv[-1], alpha_inv))

    for j in range(n_pos):
        # acc = Σ_i sig_i * α^{-i j}
        for i in range(w + 1):
            # 清 term
            for t in range(12):
                for s in range(12):
                    pass
            # 直接把 sig_i * α^{-ij} 累加进 acc
            k = 1
            for _ in range((i * j) % 4095):
                k = F.mul(k, alpha_inv)
            emit_const_mul(b, sig[i], acc, k)
    c = b.finish_circuit()
    st = c.operation_statistics()
    return st.num_toffoli_like, c.num_qubits, len(c) if hasattr(c, '__len__') else -1


if __name__ == '__main__':
    print(f'{"位置":>4}{"窗口":>6}{"T":>8}{"Q":>5}')
    for n_pos, w in ((4, 7), (16, 7)):
        T, Q, _ = chien_eval(n_pos, w)
        print(f'{n_pos:>4}{w:>6}{T:>8}{Q:>5}')
    print()
    print('⇒ 若 T=0，说明 Chien 求值在 Toffoli 上是免费的（只有 CX）')
