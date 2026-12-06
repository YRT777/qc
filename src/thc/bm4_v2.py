"""GF(2^4) 完整 BM：d_nz + CCCX 条件更新。

寄存器：
  S: q0..q15, C: q16..q31, B: q32..q47
  b: q48..q51（上一个非零 d）
  D: q52..q55（本轮 d）
  DN: q56（d_nz = d≠0）
  coef: q57..q60
  T: q61..q68（8 位临时）
  TC: q69..q76（CCCX 临时）
经典：L(b0-2), m(b3-5)
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
PRIM=0b10011
def gm(a,b):
    r=0
    while b:
        if b&1: r^=a
        b>>=1; a<<=1
        if a&0x10: a^=PRIM
    return r&0xF

def or_tree(bits, out, t1, t2, b0=0):
    """out = OR(bits)（out 初态 |0>），用 De Morgan：OR = NOT(AND(NOT))"""
    L=[]; bb=b0
    if len(bits)==1:
        L.append(f'CX {bits[0]} {out}'); return L, bb
    # t1 = AND(bits)（用链式）
    L.append(f'CCX {bits[0]} {bits[1]} {t1}')
    for j in range(2, len(bits)):
        L.append(f'CCX {t1} {bits[j]} {t2}')
        L.append(f'HMR {t1} b{bb}'); bb+=1
        L.append(f'CX {t2} {t1}')
        L.append(f'HMR {t2} b{bb}'); bb+=1
    # out = NOT(t1)
    L.append(f'X {out}')      # out=1
    L.append(f'CX {t1} {out}')  # out = 1 XOR t1 = NOT t1 if t1∈{0,1}
    L.append(f'HMR {t1} b{bb}'); bb+=1
    return L, bb

def mul4_cccx(a, b, c, t, tc, ctrl, b0=0):
    """c ^= a*b，条件 ctrl（量子比特）。每个门用 CCCX（3 输入）。
    用 2 个 CCX + 2 HMR 实现 CCCX。
    """
    L=[]; bb=b0
    for i in range(4):
        for j in range(4):
            # t[0] = ctrl & b[i]
            L.append(f'CCX {ctrl} {b[i]} {tc}')
            # t[1] = t[0] & a[j]
            L.append(f'CCX {tc} {a[j]} {tc+1 if False else "q77"}')
            L.append(f'CX q77 {t[i+j]}')
            L.append(f'HMR {tc} b{bb}'); bb+=1
            L.append(f'HMR q77 b{bb}'); bb+=1
    for k in reversed(range(4)):
        L.append(f'CX {t[4+k]} {t[k]}')
        if k+1<4: L.append(f'CX {t[4+k]} {t[k+1]}')
    for i in range(4):
        L.append(f'CX {t[i]} {c[i]}')
    for i in range(8):
        L.append(f'HMR {t[i]} b{bb}'); bb+=1
    return L, bb

if __name__ == '__main__':
    # 先验证 or_tree（d_nz）
    bits=[f'q{i}' for i in range(4)]
    L,bb = or_tree(bits, 'q10', 'q11', 'q12', 0)
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    tval = getattr(st, 'num_toffoli_like', 0)
    print(f'or_tree: {len(L)} 行, T={tval}')
    ok=0; tot=16
    for v in range(16):
        sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
        sim.use_same_registers_as(c)
        bts=[(v>>i)&1 for i in range(4)]+[0]*9
        sim.write_across_shots(km.array([km.q(i) for i in range(13)]),
                               np.array([[bool(x) for x in bts]]).T)
        sim.do(c)
        got=int(np.asarray(sim.read_across_shots(km.q(10)))[0])
        exp=1 if v else 0
        if got==exp: ok+=1
    print(f'd_nz 真值: {ok}/{tot}' + (' OK' if ok==tot else ' FAIL'))
