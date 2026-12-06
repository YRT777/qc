"""OR 树（增量法）：out = OR(bits)，out 初态 |0>。

增量：acc = x0；for j: acc = acc OR xj = acc XOR xj XOR (acc & xj)
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

def or_tree(bits, out, t1, b0=0):
    L=[]; bb=b0
    n=len(bits)
    if n==0: return L, bb
    if n==1:
        L.append(f'CX {bits[0]} {out}'); return L, bb
    L.append(f'CX {bits[0]} {out}')
    for j in range(1, n):
        L.append(f'CCX {out} {bits[j]} {t1}')
        L.append(f'CX {bits[j]} {out}')
        L.append(f'CX {t1} {out}')
        L.append(f'HMR {t1} b{bb}'); bb+=1
    return L, bb

if __name__ == '__main__':
    bits=[f'q{i}' for i in range(4)]
    L,bb = or_tree(bits, 'q10', 'q11', 0)
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'or_tree: {len(L)} 行, T={st.num_toffoli_like}')
    ok=0; tot=16
    for v in range(16):
        sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
        sim.use_same_registers_as(c)
        bts=[(v>>i)&1 for i in range(4)]+[0]*8
        sim.write_across_shots(km.array([km.q(i) for i in range(12)]),
                               np.array([[bool(x) for x in bts]]).T)
        sim.do(c)
        got=int(np.asarray(sim.read_across_shots(km.q(10)))[0])
        exp=1 if v else 0
        if got==exp: ok+=1
    print(f'd_nz 真值: {ok}/{tot} ' + ('OK' if ok==tot else 'FAIL'))
