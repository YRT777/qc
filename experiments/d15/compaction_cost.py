"""测量「根压缩」的代价：把 is_root 标记的位置收集成连续列表。

简化实现（前缀计数 + 条件写）：
  cnt = 0
  for j in 0..n-1:
     if is_root[j]:  写 j 到 lst[cnt]; cnt += 1
「写到量子索引 cnt」用逐槽比较实现 ⇒ 先量小规模，看每位置多少 CCX。
"""
import kickmix as km

DEG = 12


def build(n):
    b = km.CircuitBuilder()
    root = [b.create_quantum_register(1, f'r{j}')[0] for j in range(n)]
    lst = [b.create_quantum_register(DEG, f'l{j}') for j in range(n)]
    cnt = b.create_quantum_register(DEG, 'cnt')
    pos = b.create_quantum_register(DEG, 'pos')

    for j in range(n):
        # pos 累加（每步 +1，用常数加法链）
        # 写 j 到 lst[cnt]：逐槽比较 cnt == s
        for s in range(n):
            eq = b.create_quantum_register(1, f'eq{j}_{s}')[0]
            b.flip_if_less_than(cnt, s + 1, target=eq)      # cnt <= s
            # cnt == s 的粗略近似（用 <= 的差）
            # 条件写：lst[s] ^= j 位（当 eq 且 root[j]）
            and_q = b.create_quantum_register(1, f'and{j}_{s}')[0]
            b.init_and(eq, root[j], and_q)
            for k in range(DEG):
                if (j >> k) & 1:
                    b.cx(and_q, lst[s][k])
            b.del_and(eq, root[j], target=and_q)
        # cnt += root[j]（受控 +1：进位链，12 个 CCX 上界）
        carry = root[j]
        for k in range(DEG):
            b.cx(carry, cnt[k])
            nxt = b.create_quantum_register(1, f'cy{j}_{k}')[0]
            b.ccx(carry, cnt[k], nxt) if hasattr(b,'ccx') else None
            carry = nxt

    circ = b.finish_circuit()
    st = circ.operation_statistics()
    return st.num_toffoli_like, circ.num_qubits, len(circ)


if __name__ == '__main__':
    print(f"{'n':>4}{'T':>9}{'Q':>6}{'ops':>10}{'T/n':>8}")
    for n in (2, 4, 8):
        T, Q, ops = build(n)
        print(f'{n:>4}{T:>9,}{Q:>6}{ops:>10,}{T/n:>8.0f}')
    print()
    print('⇒ 若 T/n 随 n 线性增长 ⇒ 压缩是 O(n²) ⇒ 4095 位置不可行')
    print('⇒ 若 T/n 近似常数 ⇒ O(n) ⇒ 4095 × T/n 可估')
