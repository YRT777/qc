"""验证含簿记的 BM 一轮（对拍古典 BM 的单步）。"""
import numpy as np
import kickmix as km
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/d15')
from bm_round_book import build, DEG, LB

F = km.GF2Field(12)


def read_word(sim, arr):
    v = 0
    for k in range(DEG):
        v |= int(np.asarray(sim.read_across_shots(arr[k]))[0]) << k
    return v


def read_small(sim, arr, n):
    v = 0
    for k in range(n):
        v |= int(np.asarray(sim.read_across_shots(arr[k]))[0]) << k
    return v


def run_case(circ, reg, S_vals, sig_vals, P_vals, bval, Lval):
    sim = km.Simulator(batch_size=1, debug_print=False, seed=9)
    sim.use_same_registers_as(circ)
    wires, vals = [], []
    for arr, v in zip(reg['S'], S_vals):
        for k in range(DEG):
            wires.append(arr[k]); vals.append((v >> k) & 1)
    for arr, v in zip(reg['sig'], sig_vals):
        for k in range(DEG):
            wires.append(arr[k]); vals.append((v >> k) & 1)
    for arr, v in zip(reg['P'], P_vals):
        for k in range(DEG):
            wires.append(arr[k]); vals.append((v >> k) & 1)
    for k in range(DEG):
        wires.append(reg['b'][k]); vals.append((bval >> k) & 1)
    for k in range(LB):
        wires.append(reg['L'][k]); vals.append((Lval >> k) & 1)
    sim.write_across_shots(km.array(wires), np.array([[bool(x) for x in vals]]).T)
    sim.do(circ)
    return {
        'sig': [read_word(sim, a) for a in reg['sig']],
        'P': [read_word(sim, a) for a in reg['P']],
        'b': read_word(sim, reg['b']),
        'L': read_small(sim, reg['L'], LB),
        'd': read_word(sim, reg['d']),
    }


def main():
    w, r = 4, 5
    circ, reg, _ = build(r, w)
    st = circ.operation_statistics()
    print(f'第 {r} 轮（w={w}）: Q={circ.num_qubits}  T={st.num_toffoli_like}')

    rng = np.random.default_rng(21)
    ok = {'sig': 0, 'P': 0, 'b': 0, 'L': 0}
    trials = 6
    for t in range(trials):
        S_vals = [int(rng.integers(1, 4096)) for _ in range(w + 1)]
        sig_vals = [1] + [int(rng.integers(1, 4096)) for _ in range(w + 1)]
        P_vals = [int(rng.integers(1, 4096)) for _ in range(w + 1)]
        bval = int(rng.integers(1, 4096))
        Lval = int(rng.integers(0, 4))
        out = run_case(circ, reg, S_vals, sig_vals, P_vals, bval, Lval)

        # 古典
        d = S_vals[w]
        for i in range(1, w + 1):
            d = F.add(d, F.mul(sig_vals[i], S_vals[w - i]))
        coef = 0 if d == 0 else F.mul(d, F.invert(bval))
        # σ 有 w+2 个字，P 只有 w+1 个 ⇒ i=w+1 处不加
        sig_exp = []
        for i in range(w + 2):
            add = F.mul(coef, P_vals[i]) if i < len(P_vals) else 0
            sig_exp.append(F.add(sig_vals[i], add))
        br = (d != 0) and (2 * Lval <= r)
        if br:
            P_exp = sig_vals[:w + 1]         # P ← σ_old（只取前 w+1 个）
            b_exp = d
            L_exp = (r + 1 - Lval) % (1 << LB)
        else:
            P_exp = [0] + P_vals[:-1]        # P ← P·x（左移）
            b_exp = bval
            L_exp = Lval
        ok['sig'] += (out['sig'] == sig_exp)
        ok['P'] += (out['P'] == P_exp)
        ok['b'] += (out['b'] == b_exp)
        ok['L'] += (out['L'] == L_exp)
        if out['sig'] != sig_exp or out['P'] != P_exp:
            print(f'  案例 {t}: d={d} br={br}')
            print(f'    σ got {out["sig"]}\n      exp {sig_exp}')
            print(f'    P got {out["P"]}\n      exp {P_exp}')
    print(f"σ {ok['sig']}/{trials}  P {ok['P']}/{trials}  b {ok['b']}/{trials}  L {ok['L']}/{trials}")


if __name__ == '__main__':
    main()
