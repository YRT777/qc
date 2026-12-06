"""6 输入 AND：2 根 ancilla + HMR 复用（5 T）。验证真值。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

def build_and6(a, t1, t2, t3, flag, b0):
    L = []
    b = b0
    L.append(f'CCX {a[0]} {a[1]} {t1}')      # t1 = a1&a2
    L.append(f'CCX {a[2]} {a[3]} {t2}')      # t2 = a3&a4
    L.append(f'CCX {t1} {t2} {t3}')          # t3 = a1..a4
    L.append(f'HMR {t1} b{b}'); b += 1
    L.append(f'HMR {t2} b{b}'); b += 1
    L.append(f'CX {t3} {t1}')                # t1 = 累积
    L.append(f'HMR {t3} b{b}'); b += 1
    L.append(f'CCX {a[4]} {a[5]} {t2}')      # t2 = a5&a6
    L.append(f'CCX {t1} {t2} {t3}')          # t3 = a1..a6
    L.append(f'HMR {t1} b{b}'); b += 1
    L.append(f'HMR {t2} b{b}'); b += 1
    L.append(f'CX {t3} {flag}')              # flag ^= AND
    L.append(f'HMR {t3} b{b}')
    return L

if __name__ == '__main__':
    a = [f'q{i}' for i in range(6)]
    t1, t2, t3, flag = 'q10', 'q11', 'q12', 'q13'
    L = build_and6(a, t1, t2, t3, flag, 0)
    ccx = sum(1 for x in L if x.startswith('CCX'))
    hmr = sum(1 for x in L if x.startswith('HMR'))
    c = km.Circuit('\n'.join(L))
    st = c.operation_statistics()
    print(f'6 输入 AND: {len(L)} 行（CCX {ccx}, HMR {hmr}），Q={c.num_qubits}, 静态T={st.num_toffoli_like}')
    B = 1 << 6
    sim = km.Simulator(batch_size=B, debug_print=False, seed=1)
    sim.use_same_registers_as(c)
    vals = np.zeros((6, B), dtype=bool)
    for b in range(B):
        for j in range(6): vals[j, b] = (b >> j) & 1
    sim.write_across_shots(km.array([km.q(j) for j in range(6)]), vals)
    sim.do(c)
    got = np.asarray(sim.read_across_shots(km.q(13))).astype(int)
    exp = np.all(vals, axis=0).astype(int)
    ok = int((got == exp).sum())
    print(f'真值验证（64 种）: {ok}/{B} {"✓" if ok==B else "✗"}')
    for q in (10, 11, 12):
        rest = np.asarray(sim.read_across_shots(km.q(q))).astype(int)
        print(f'  q{q} 末值全 0: {bool((rest==0).all())}')
