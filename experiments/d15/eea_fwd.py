"""前向 EEA 电路（前沿结构：r 就地缩小 + 商项填腾出的槽位，70 字）。

设计：
  - 一个 70 字数组 W[0..69]
  - 第 i 步：r 占 W[0 .. dr]（dr 递减），商项 q_j 存在 W[70-i .. 69]（从顶部往下）
  - 每步只对 r 的当前窗口做乘减 ⇒ 工作量递减（与前沿实测一致）

本文件只量成本，功能验证下一步做。
"""
import kickmix as km

F = km.GF2Field(12)
DEG = 12
NW = 70
N_ITER = 70        # 最坏 2t


def build(n_iter=N_ITER, nw=NW):
    b = km.CircuitBuilder()
    W = [b.create_quantum_register(DEG, f'w{i}') for i in range(nw)]
    q = b.create_quantum_register(DEG, 'q')

    for it in range(n_iter):
        dr = max(1, nw - 1 - it)       # r 的窗口（递减）
        # 1) q = W[dr] / W[dr-1]（用相邻两字估算）
        ratio, sc = b.init_gf2_div_with_scaffold(W[dr], W[dr - 1], field=F)
        for k in range(DEG):
            b.cx(ratio[k], q[k])
        b.del_gf2_div_with_scaffold(W[dr], W[dr - 1], target=ratio, scaffold=sc, field=F)
        b.free(sc + ratio)
        # 2) r 窗口内乘减（工作量 = dr+1）
        for j in range(dr + 1):
            if j + 1 <= dr:
                b.ixor_gf2_mul(q, W[j + 1], target=W[j], field=F)
        # 3) 商项存到顶部槽位
        for k in range(DEG):
            b.cx(q[k], W[nw - 1 - it][k] if it < nw else W[0][k])

    circ = b.finish_circuit()
    st = circ.operation_statistics()
    return st.num_toffoli_like, circ.num_qubits, n_iter


if __name__ == '__main__':
    for n in (1, 10, 35, 70):
        T, Q, it = build(n)
        print(f'{it:>2} 轮: T={T:>9,}  Q={Q:>5}')
    print()
    print('目标：70 轮 ≤ 290,000（前沿 368,750）；35 轮 ≤ 145,000')
