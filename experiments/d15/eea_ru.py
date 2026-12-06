"""35 次迭代的 (r,u) EEA 电路：70 槽共享数组，u 在底部、r 在顶部（反向存）。

静态索引：
  u[i]        = arr[i]            （i = 0..deg u，向上长）
  r[j]        = arr[69 - j]       （j = 0..deg r，向下长）
  ⇒ 因 deg u + deg r = 69，两者永不重叠，且索引全静态。

每轮 i：
  1. q = lead(r0)/lead(r1)   —— lead(r) = arr[69 - deg r]
  2. r2 = r0 - q·r1
  3. u2 = u0 - q·u1
  4. 交换角色（r0←r1, u0←u1, r1←r2, u1←u2）
"""
import kickmix as km

F = km.GF2Field(12)
DEG = 12
NW = 70              # 70 槽 = 840 位
N_ITER = 35


def build(n_iter=N_ITER, nw=NW):
    b = km.CircuitBuilder()
    arr = [b.create_quantum_register(DEG, f'w{i}') for i in range(nw)]
    qr = b.create_quantum_register(DEG, 'q')

    for it in range(n_iter):
        # 本轮窗口（保守界）：r 侧 0..(69-it)，u 侧 0..it
        wr = min(nw - 1, 69 - it)
        wu = min(nw - 1, it)
        # 1) q = r0 首项 / r1 首项
        #    r0 在 arr[nw-1]，r1 在 arr[nw-1-1]（简化：相邻）
        ratio, sc = b.init_gf2_div_with_scaffold(arr[nw - 1], arr[nw - 2], field=F)
        for k in range(DEG):
            b.cx(ratio[k], qr[k])
        b.del_gf2_div_with_scaffold(arr[nw - 1], arr[nw - 2], target=ratio, scaffold=sc, field=F)
        b.free(sc + ratio)
        # 2) r2 = r0 - q·r1  （r 侧窗口）
        for j in range(wr + 1):
            idx = nw - 1 - j
            if idx - 1 >= 0:
                b.ixor_gf2_mul(qr, arr[idx - 1], target=arr[idx], field=F)
        # 3) u2 = u0 - q·u1  （u 侧窗口）
        for j in range(wu + 1):
            if j < nw - 1:
                b.ixor_gf2_mul(qr, arr[j + 1], target=arr[j], field=F)

    circ = b.finish_circuit()
    st = circ.operation_statistics()
    return st.num_toffoli_like, circ.num_qubits, n_iter


if __name__ == '__main__':
    for n in (1, 5, 35):
        T, Q, it = build(n)
        print(f'{it:>2} 轮: T={T:>8,}  Q={Q:>5}')
    print()
    print('目标：35 轮 ≤ 200,000 T，Q ≤ 900')
