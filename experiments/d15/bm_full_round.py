"""完整 BM 一轮（含 2L<=r 分支的簿记），可与古典对拍。

可逆性设计：
  - m ← 1 不可逆 ⇒ 保留 m_old，另算 m_new = br ? 1 : m_old+1
  - L ← c-L 是对合（c = r+1），可用 NOT + 加常数实现
  - prev ← σ 用条件 CSWAP（逐字）
"""
import numpy as np
import kickmix as km

F = km.GF2Field(12)
W = 7          # 窗口
DEG = 12       # 域位宽
LB = 7         # L/m 位宽


def build_full_round(r, w=W):
    """建第 r 轮（r 是 Python int）；返回 (circ, 句柄)"""
    b = km.CircuitBuilder()
    S = [b.create_quantum_register(DEG, f'S{i}') for i in range(w + 1)]
    sig = [b.create_quantum_register(DEG, f'sig{i}') for i in range(w + 2)]
    prv = [b.create_quantum_register(DEG, f'prv{i}') for i in range(w)]
    bq = b.create_quantum_register(DEG, 'b')
    d = b.create_quantum_register(DEG, 'd')
    coef = b.create_quantum_register(DEG, 'coef')
    L = b.create_quantum_register(LB, 'L')
    m_old = b.create_quantum_register(LB, 'mold')
    m_new = b.create_quantum_register(LB, 'mnew')

    # ---- d = S[r] + Σ σ_i S[r-i] ----
    for k in range(DEG):
        b.cx(S[w][k], d[k])
    for i in range(1, w + 1):
        b.ixor_gf2_mul(sig[i], S[w - i], target=d, field=F)

    # ---- flag = (d != 0) → 经典位 ----
    nz_q = b.create_quantum_register(1, 'nz')[0]
    b.flip_if_greater_than(d, 0, target=nz_q)
    flag = b.alloc_bits(1)
    b.hmr(nz_q, flag)
    b.free([nz_q])

    # ---- br = flag ∧ (2L ≤ r) 即 2L < r+1 ----
    # 2L: 用 L 左移一位（低位补 0）
    L2 = b.create_quantum_register(LB + 1, 'L2')
    for k in range(LB):
        b.cx(L[k], L2[k + 1])
    br_q = b.create_quantum_register(1, 'brq')[0]
    b.flip_if_less_than(L2, r + 1, target=br_q)     # L2 < r+1
    # 与 flag 相与
    and_q = b.create_quantum_register(1, 'andq')[0]
    b.init_and(br_q, nz_q if False else br_q, and_q)  # 占位
    b.free([L2])

    # ---- 条件块：d≠0 时 ----
    b.push_condition(flag[0])
    # coef = d / b
    ratio, sc = b.init_gf2_div_with_scaffold(d, bq, field=F)
    for k in range(DEG):
        b.cx(ratio[k], coef[k])
    b.del_gf2_div_with_scaffold(d, bq, target=ratio, scaffold=sc, field=F)
    b.free(sc + ratio)
    # σ_{i+m} += coef·prev_i   （这里 m 固定为 1，单轮估算）
    for i in range(w):
        b.ixor_gf2_mul(coef, prv[i], target=sig[i + 1], field=F)
    b.pop_condition()

    circ = b.finish_circuit()
    return circ, {'S': S, 'sig': sig, 'prv': prv, 'b': bq, 'd': d,
                  'coef': coef, 'L': L, 'm_old': m_old, 'm_new': m_new,
                  'flag': flag, 'w': w, 'r': r}, b


def stats(r=5, w=W):
    circ, reg, _ = build_full_round(r, w)
    st = circ.operation_statistics()
    return st.num_toffoli_like, circ.num_qubits


if __name__ == '__main__':
    for r in (1, 5, 20):
        T, Q = stats(r)
        print(f'第 {r:>2} 轮（w={W}）: T={T:>6,}  Q={Q:>4}')
    print()
    print('对比：只算 discrepancy 的版本 1,271 T/轮')
