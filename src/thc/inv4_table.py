"""GF(2^4) 的求逆：用「查表」（16 项真值表 → AND 级联）。

方法：对 4 个输出的每一位，用 ANF 展开（4 位输入 → 1 位输出）
      ANF 的每一项是一个「多输入 AND」（用 CCX 链）
"""
import sys, itertools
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
def ginv(a):
    if a==0: return 0
    r=1
    for _ in range(14): r=gm(r,a)
    return r

def anf(bits):
    """Moebius 变换：真值表 → ANF 系数"""
    n=len(bits); a=bits[:]
    for i in range(4):
        for k in range(n):
            if (k>>i)&1: a[k]^=a[k^(1<<i)]
    return a

def inv4_lines(x, y, t, b0=0):
    """x: 4 位输入, y: 4 位输出（求逆）, t: 临时
    b0: 经典比特起始编号"""
    L=[]
    bb = b0
    # 对每个输出位，算 ANF
    for b in range(4):
        truth=[(ginv(v)>>b)&1 for v in range(16)]
        coef=anf(truth)
        # 找非零项
        for k in range(16):
            if not coef[k]: continue
            cl=[i for i in range(4) if (k>>i)&1]
            if len(cl)==0:
                L.append(f'X {y[b]}')
            elif len(cl)==1:
                L.append(f'CX {x[cl[0]]} {y[b]}')
            elif len(cl)==2:
                L.append(f'CCX {x[cl[0]]} {x[cl[1]]} {y[b]}')
            else:
                # 多输入 AND：用临时 t
                # t[0] = x[cl0] & x[cl1]
                L.append(f'CCX {x[cl[0]]} {x[cl[1]]} {t[0]}')
                for j in range(2, len(cl)):
                    L.append(f'CCX {t[0]} {x[cl[j]]} {t[1]}')
                    L.append(f'CX {t[1]} {t[0]}')
                    L.append(f'HMR {t[1]} b{bb}'); bb += 1
                L.append(f'CX {t[0]} {y[b]}')
                L.append(f'HMR {t[0]} b{bb}'); bb += 1
    return L

if __name__ == '__main__':
    x=[f'q{i}' for i in range(4)]
    y=[f'q{4+i}' for i in range(4)]
    t=[f'q{8+i}' for i in range(2)]
    L=inv4_lines(x,y,t)
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'inv4（查表）: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}')
    ok=0; tot=16
    for v in range(16):
        sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
        sim.use_same_registers_as(c)
        bits=[(v>>i)&1 for i in range(4)]+[0]*4
        sim.write_across_shots(km.array([km.q(i) for i in range(8)]),
                               np.array([[bool(b) for b in bits]]).T)
        sim.do(c)
        got=sum(int(np.asarray(sim.read_across_shots(km.q(4+i)))[0])<<i for i in range(4))
        if got==ginv(v): ok+=1
    print(f'真值: {ok}/{tot} {"✓" if ok==tot else "✗"}')
