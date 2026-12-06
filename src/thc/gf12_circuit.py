"""GF(2^12) 乘法的可逆电路（kickmix）。

本原多项式：x^12 + x^6 + x^4 + x + 1（0x1053）
⇒ 模约简：x^(12+k) = x^(6+k) + x^(4+k) + x^(1+k) + x^k

结构：
  1) 移位-加：for i,j in 0..11: CCX b[i], a[j] -> c[i+j]       144 CCX
  2) 模约简：for k in 0..11: c[12+k] 控制 c[k], c[k+1], c[k+4], c[k+6]   （纯 CNOT）
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

N = 12

def gf12_mul_lines(a0=0, b0=N, c0=2*N):
    """a: a0..a0+11, b: b0..b0+11, c: c0..c0+23（24 位结果）"""
    L = []
    for i in range(N):
        for j in range(N):
            L.append(f'CCX q{b0+i} q{a0+j} q{c0+i+j}')
    # 模约简：高 12 位，**从高到低**（先消 c[23]，避免新产生的高位）
    for k in reversed(range(N)):
        for off in (0, 1, 4, 6):
            tgt = k + off
            if tgt < 2*N:
                L.append(f'CX q{c0+N+k} q{c0+tgt}')
    return L

if __name__ == '__main__':
    L = gf12_mul_lines()
    ccx = sum(1 for x in L if x.startswith('CCX'))
    cx = sum(1 for x in L if x.startswith('CX '))
    print(f'电路: {len(L)} 行（CCX {ccx} + CX {cx}）')
    c = km.Circuit('\n'.join(L))
    st = c.operation_statistics()
    print(f'  Q={c.num_qubits}, 静态T={st.num_toffoli_like}')
    print()
    # 抽样验证（用 kickmix 的 GF2Field 做参考）
    f = km.GF2Field(12)
    rng = np.random.default_rng(0)
    ok = 0; tot = 40
    for _ in range(tot):
        x = int(rng.integers(1, 4096)); y = int(rng.integers(1, 4096))
        exp = f.mul(x, y)
        sim = km.Simulator(batch_size=1, debug_print=False, seed=1)
        sim.use_same_registers_as(c)
        bits = [(x>>i)&1 for i in range(N)] + [(y>>i)&1 for i in range(N)]
        sim.write_across_shots(km.array([km.q(i) for i in range(2*N)]),
                               np.array([[bool(v) for v in bits]]).T)
        sim.do(c)
        got = sum(int(np.asarray(sim.read_across_shots(km.q(2*N+i)))[0])<<i for i in range(N))
        if got == exp: ok += 1
    print(f'真值抽样验证: {ok}/{tot} 正确')
