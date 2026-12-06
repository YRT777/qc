"""GF(2^4) 求逆：查表 + 正确的链式 AND（每加一输入 1 T）。"""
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
def ginv(a):
    if a==0: return 0
    r=1
    for _ in range(14): r=gm(r,a)
    return r
def anf(bits):
    n=len(bits); a=bits[:]
    for i in range(4):
        for k in range(n):
            if (k>>i)&1: a[k]^=a[k^(1<<i)]
    return a

def and_multi(inputs, out, tmp, b0):
    L=[]; bb=b0
    if len(inputs)==0: return L, bb
    if len(inputs)==1:
        L.append(f'CX {inputs[0]} {out}'); return L, bb
    L.append(f'CCX {inputs[0]} {inputs[1]} {out}')
    for j in range(2, len(inputs)):
        L.append(f'CCX {out} {inputs[j]} {tmp}')
        L.append(f'HMR {out} b{bb}'); bb+=1
        L.append(f'CX {tmp} {out}')
        L.append(f'HMR {tmp} b{bb}'); bb+=1
    return L, bb

def inv4(x, y, t1, t2, b0=0):
    L=[]; bb=b0
    for b in range(4):
        truth=[(ginv(v)>>b)&1 for v in range(16)]
        coef=anf(truth)
        for k in range(16):
            if not coef[k]: continue
            cl=[x[i] for i in range(4) if (k>>i)&1]
            if len(cl)==0:
                L.append(f'X {y[b]}')
            elif len(cl)==1:
                L.append(f'CX {cl[0]} {y[b]}')
            elif len(cl)==2:
                L.append(f'CCX {cl[0]} {cl[1]} {y[b]}')
            else:
                sub, bb = and_multi(cl, t1, t2, bb)
                L += sub
                L.append(f'CX {t1} {y[b]}')
                L.append(f'HMR {t1} b{bb}'); bb+=1
    return L

if __name__ == '__main__':
    x=[f'q{i}' for i in range(4)]
    y=[f'q{4+i}' for i in range(4)]
    t1='q8'; t2='q9'
    L=inv4(x,y,t1,t2)
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'inv4: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}')
    ok=0; tot=16
    for v in range(16):
        sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
        sim.use_same_registers_as(c)
        bits=[(v>>i)&1 for i in range(4)]+[0]*6
        sim.write_across_shots(km.array([km.q(i) for i in range(10)]),
                               np.array([[bool(b) for b in bits]]).T)
        sim.do(c)
        got=sum(int(np.asarray(sim.read_across_shots(km.q(4+i)))[0])<<i for i in range(4))
        if got==ginv(v): ok+=1
    print(f'真值: {ok}/{tot} {"✓" if ok==tot else "✗"}')
