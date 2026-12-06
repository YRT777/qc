"""1 轮 BM 的正确性对拍：电路算的 d 是否等于古典值。

用 km.Simulator 直接跑电路，读寄存器。
"""
import numpy as np
import kickmix as km

F = km.GF2Field(12)


def build_round(w=3, n_syn=4):
    """建一轮电路，返回 (circuit, 寄存器句柄)"""
    b = km.CircuitBuilder()
    S = [b.create_quantum_register(12, f'S{i}') for i in range(w + 1)]
    sig = [b.create_quantum_register(12, f'sig{i}') for i in range(w + 2)]
    bq = b.create_quantum_register(12, 'b')
    d = b.create_quantum_register(12, 'd')

    # d ← S_w
    for k in range(12):
        b.cx(S[w][k], d[k])
    # d += Σ_{i=1..w} σ_i · S_{w-i}
    for i in range(1, w + 1):
        b.ixor_gf2_mul(sig[i], S[w - i], target=d, field=F)
    circ = b.finish_circuit()
    return circ, {'S': S, 'sig': sig, 'b': bq, 'd': d, 'w': w}, b


def classical_d(S_vals, sig_vals, w):
    """d = S[w] + Σ_{i=1..w} sig[i]*S[w-i]"""
    d = S_vals[w]
    for i in range(1, w + 1):
        d = F.add(d, F.mul(sig_vals[i], S_vals[w - i]))
    return d


def bits_of(v, n=12):
    return [(v >> i) & 1 for i in range(n)]


def main():
    w = 3
    circ, reg, b = build_round(w)
    st = circ.operation_statistics()
    print(f'1 轮（w={w}）: Q={circ.num_qubits}  T={st.num_toffoli_like}')

    rng = np.random.default_rng(3)
    ok = 0
    trials = 6
    for t in range(trials):
        S_vals = [int(rng.integers(1, 4096)) for _ in range(w + 1)]
        sig_vals = [1] + [int(rng.integers(1, 4096)) for _ in range(w + 1)]

        # 所有输入的比特（按寄存器顺序拼接）
        all_bits = []
        for arr in reg['S'] + reg['sig'] + [reg['b']]:
            all_bits += [0] * 12          # b 置 0
        # 实际写入：按 wire 索引写
        sim = km.Simulator(batch_size=1, debug_print=False, seed=1 + t)
        sim.use_same_registers_as(circ)
        wires = []
        vals = []
        for arr, v in zip(reg['S'], S_vals):
            for k in range(12):
                wires.append(arr[k]); vals.append((v >> k) & 1)
        for arr, v in zip(reg['sig'], sig_vals):
            for k in range(12):
                wires.append(arr[k]); vals.append((v >> k) & 1)
        sim.write_across_shots(km.array(wires), np.array([[bool(x) for x in vals]]).T)
        sim.do(circ)
        # 读 d
        got = 0
        for k in range(12):
            bit = int(np.asarray(sim.read_across_shots(reg['d'][k]))[0])
            got |= bit << k
        exp = classical_d(S_vals, sig_vals, w)
        if got == exp:
            ok += 1
        else:
            print(f'  案例 {t}: got={got} exp={exp} (S={S_vals}, sig={sig_vals})')
    print(f'1 轮 d 正确性: {ok}/{trials}')


if __name__ == '__main__':
    main()
