"""12 输入 AND：3 根 ancilla + HMR 复用（11 T）。验证真值。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

def build_and12(a, t1, t2, t3, flag, b0):
    """a: 12 输入线, t1/t2/t3: 干净 ancilla, flag: 目标, b0: 经典比特起始"""
    L = []
    b = b0
    L.append(f'CCX {a[0]} {a[1]} {t1}')          # t1 = a1&a2
    L.append(f'CCX {a[2]} {a[3]} {t2}')          # t2 = a3&a4
    L.append(f'CCX {t1} {t2} {t3}')              # t3 = a1..a4
    L.append(f'HMR {t1} b{b}'); b += 1           # 清 t1
    L.append(f'HMR {t2} b{b}'); b += 1           # 清 t2
    L.append(f'CX {t3} {t1}')                    # t1 = 累积值
    L.append(f'HMR {t3} b{b}'); b += 1           # 清 t3
    for k in range(2, 6):                        # a5..a12（4 组）
        L.append(f'CCX {a[2*k]} {a[2*k+1]} {t2}')   # t2 = a(2k+1)&a(2k+2)
        L.append(f'CCX {t1} {t2} {t3}')             # t3 = 累积 & t2
        L.append(f'HMR {t1} b{b}'); b += 1
        L.append(f'HMR {t2} b{b}'); b += 1
        L.append(f'CX {t3} {t1}')
        L.append(f'HMR {t3} b{b}'); b += 1
    L.append(f'CX {t1} {flag}')                  # flag ^= AND
    L.append(f'HMR {t1} b{b}')                   # 清最后的累积
    return L

if __name__ == '__main__':
    a = [f'q{i}' for i in range(12)]
    t1, t2, t3, flag = 'q20', 'q21', 'q22', 'q23'
    L = build_and12(a, t1, t2, t3, flag, 0)
    ccx = sum(1 for x in L if x.startswith('CCX'))
    hmr = sum(1 for x in L if x.startswith('HMR'))
    c = km.Circuit('\n'.join(L))
    st = c.operation_statistics()
    print(f'电路: {len(L)} 行（CCX {ccx}, HMR {hmr}）')
    print(f'  Q={c.num_qubits}, bits={c.num_bits}, 静态T={st.num_toffoli_like}')
    print()
    # 真值验证：对 2^12 = 4096 种输入，比较 flag 与 AND
    B = 1 << 12
    sim = km.Simulator(batch_size=B, debug_print=False, seed=1)
    sim.use_same_registers_as(c)
    vals = np.zeros((12, B), dtype=bool)
    for b in range(B):
        for j in range(12): vals[j, b] = (b >> j) & 1
    sim.write_across_shots(km.array([km.q(j) for j in range(12)]), vals)
    sim.do(c)
    got = np.asarray(sim.read_across_shots(km.q(23))).astype(int)
    exp = np.all(vals, axis=0).astype(int)
    ok = int((got == exp).sum())
    print(f'真值验证（2^12 = {B} 种输入）: {ok}/{B} {"✓" if ok==B else "✗"}')
    # ancilla 是否回到 0
    for q in (20, 21, 22):
        rest = np.asarray(sim.read_across_shots(km.q(q))).astype(int)
        print(f'  q{q} 末值全 0: {bool((rest==0).all())}')
