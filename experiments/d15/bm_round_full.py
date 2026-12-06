"""BM 一轮（核心 + coef + σ 更新），模拟对拍。

先不算 L/m 簿记（那是下一步）。验证：
  d       = S[r] + Σ_{i=1..w} σ_i·S[r-i]
  coef    = d/b          （d≠0 时）
  σ'_{i+1}= σ_{i+1} + coef·prev_i  （d≠0 时）
"""
import numpy as np
import kickmix as km

F = km.GF2Field(12)
DEG = 12
W = 4          # 小窗口先验正确性


def build(r, w=W):
    b = km.CircuitBuilder()
    S = [b.create_quantum_register(DEG, f'S{i}') for i in range(w + 1)]
    sig = [b.create_quantum_register(DEG, f'sig{i}') for i in range(w + 2)]
    prv = [b.create_quantum_register(DEG, f'prv{i}') for i in range(w)]
    bq = b.create_quantum_register(DEG, 'breg')
    d = b.create_quantum_register(DEG, 'd')
    coef = b.create_quantum_register(DEG, 'coef')

    # d = S[r] + Σ σ_i S[r-i]
    for k in range(DEG):
        b.cx(S[w][k], d[k])
    for i in range(1, w + 1):
        b.ixor_gf2_mul(sig[i], S[w - i], target=d, field=F)

    # d!=0 的量子标志（簿记要用）
    nz_q = b.create_quantum_register(1, 'nz')[0]
    b.flip_if_greater_than(d, 0, target=nz_q)

    # coef = d / b（不受控：d=0 时 coef=0，后续加 0 无副作用）
    ratio, sc = b.init_gf2_div_with_scaffold(d, bq, field=F)
    for k in range(DEG):
        b.cx(ratio[k], coef[k])
    b.del_gf2_div_with_scaffold(d, bq, target=ratio, scaffold=sc, field=F)
    b.free(sc + ratio)
    # σ_{i+1} += coef·prev_i
    for i in range(w):
        b.ixor_gf2_mul(coef, prv[i], target=sig[i + 1], field=F)

    circ = b.finish_circuit()
    return circ, {'S': S, 'sig': sig, 'prv': prv, 'b': bq, 'd': d, 'coef': coef,
                  'nz': nz_q, 'w': w, 'r': r}, b


def bits(v, n):
    return [(v >> i) & 1 for i in range(n)]


def run_case(circ, reg, S_vals, sig_vals, prv_vals, bval):
    sim = km.Simulator(batch_size=1, debug_print=False, seed=42)
    sim.use_same_registers_as(circ)
    wires, vals = [], []
    for arr, v in zip(reg['S'], S_vals):
        for k in range(DEG):
            wires.append(arr[k]); vals.append((v >> k) & 1)
    for arr, v in zip(reg['sig'], sig_vals):
        for k in range(DEG):
            wires.append(arr[k]); vals.append((v >> k) & 1)
    for arr, v in zip(reg['prv'], prv_vals):
        for k in range(DEG):
            wires.append(arr[k]); vals.append((v >> k) & 1)
    for k in range(DEG):
        wires.append(reg['b'][k]); vals.append((bval >> k) & 1)
    sim.write_across_shots(km.array(wires), np.array([[bool(x) for x in vals]]).T)
    sim.do(circ)
    out = {}
    for name in ('d', 'coef'):
        v = 0
        for k in range(DEG):
            v |= int(np.asarray(sim.read_across_shots(reg[name][k]))[0]) << k
        out[name] = v
    out['sig'] = []
    for arr in reg['sig']:
        v = 0
        for k in range(DEG):
            v |= int(np.asarray(sim.read_across_shots(arr[k]))[0]) << k
        out['sig'].append(v)
    return out


def main():
    w = W
    r = 5
    circ, reg, _ = build(r, w)
    st = circ.operation_statistics()
    print(f'一轮（w={w}）: Q={circ.num_qubits}  T={st.num_toffoli_like}')

    rng = np.random.default_rng(77)
    ok_d = ok_c = ok_s = 0
    trials = 6
    for t in range(trials):
        S_vals = [int(rng.integers(1, 4096)) for _ in range(w + 1)]
        sig_vals = [1] + [int(rng.integers(1, 4096)) for _ in range(w + 1)]
        prv_vals = [int(rng.integers(1, 4096)) for _ in range(w)]
        bval = int(rng.integers(1, 4096))
        out = run_case(circ, reg, S_vals, sig_vals, prv_vals, bval)

        # 古典
        d_exp = S_vals[w]
        for i in range(1, w + 1):
            d_exp = F.add(d_exp, F.mul(sig_vals[i], S_vals[w - i]))
        if d_exp != 0:
            coef_exp = F.mul(d_exp, F.invert(bval))
            sig_exp = sig_vals[:]
            for i in range(w):
                sig_exp[i + 1] = F.add(sig_exp[i + 1], F.mul(coef_exp, prv_vals[i]))
        else:
            coef_exp = 0
            sig_exp = sig_vals[:]

        ok_d += (out['d'] == d_exp)
        ok_c += (out['coef'] == coef_exp)
        ok_s += (out['sig'] == sig_exp)
        if out['d'] != d_exp or out['coef'] != coef_exp:
            print(f'  案例 {t}: d {out["d"]}/{d_exp}  coef {out["coef"]}/{coef_exp}')

    print(f'd 正确 {ok_d}/{trials}   coef 正确 {ok_c}/{trials}   σ 更新正确 {ok_s}/{trials}')


if __name__ == '__main__':
    main()
