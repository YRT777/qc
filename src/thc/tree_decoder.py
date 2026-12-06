"""树形 GF(2^4) RS 解码器（BM + Chien + Forney + phase）。

目标：验证「树形架构」可行，再放大到 GF(2^12)。

寄存器：
  S: q0..q15（4 个 syndrome，各 4 位）
  C: q16..q31（4 个系数，各 4 位）
  B: q32..q47（4 个系数）
  b: q48..q51（discrepancy）
  L/m: q52..q57（小整数）
  coef: q58..q61（d/b）
  T: q62..q93（树形乘法的临时）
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

def bm_classic(synd):
    C=[1]; B=[1]; L=0; m=1; b=1
    for i in range(len(synd)):
        d=synd[i]
        for j in range(1,L+1):
            if j<len(C): d^=gm(C[j],synd[i-j])
        if d==0: m+=1
        elif 2*L<=i:
            T=C[:]; coef=gm(d, gf_inv(b)) if b else 0
            need=len(B)+m
            while len(C)<need: C.append(0)
            for j in range(len(B)): C[j+m]^=gm(coef,B[j])
            L=i+1-L; B=T; b=d; m=1
        else:
            coef=gm(d, gf_inv(b)) if b else 0
            need=len(B)+m
            while len(C)<need: C.append(0)
            for j in range(len(B)): C[j+m]^=gm(coef,B[j])
            m+=1
    return C[:L+1]

def gf_inv(a):
    if a==0: return 0
    r=1
    for _ in range(14): r=gm(r,a)
    return r

# ---------- GF(2^4) 乘法的树形电路 ----------
def mul4_lines(a_bits, b_bits, c_bits):
    """16 CCX（学校），带模约简"""
    L=[]
    for i in range(4):
        for j in range(4):
            L.append(f'CCX {b_bits[i]} {a_bits[j]} {c_bits[i+j]}')
    for k in reversed(range(4)):
        L.append(f'CX {c_bits[4+k]} {c_bits[k]}')
        if k+1<4: L.append(f'CX {c_bits[4+k]} {c_bits[k+1]}')
    return L

def mul4_out(a_bits, b_bits, c_bits):
    L=[]
    for k in range(4):
        if k+1<4: L.append(f'CX {c_bits[4+k]} {c_bits[k+1]}')
        L.append(f'CX {c_bits[4+k]} {c_bits[k]}')
    for i in reversed(range(4)):
        for j in reversed(range(4)):
            L.append(f'CCX {b_bits[i]} {a_bits[j]} {c_bits[i+j]}')
    return L

if __name__ == '__main__':
    # 先验证 mul4 电路（16 CCX）
    L = mul4_lines([f'q{i}' for i in range(4)], [f'q{4+i}' for i in range(4)],
                   [f'q{8+i}' for i in range(8)])
    c = km.Circuit('\n'.join(L))
    st = c.operation_statistics()
    print(f'mul4: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}')
    ok=0; tot=0
    for x in range(16):
        for y in range(16):
            sim = km.Simulator(batch_size=1, debug_print=False, seed=1)
            sim.use_same_registers_as(c)
            bits=[(x>>i)&1 for i in range(4)]+[(y>>i)&1 for i in range(4)]
            sim.write_across_shots(km.array([km.q(i) for i in range(8)]),
                                   np.array([[bool(v) for v in bits]]).T)
            sim.do(c)
            got=sum(int(np.asarray(sim.read_across_shots(km.q(8+i)))[0])<<i for i in range(4))
            tot+=1
            if got==gm(x,y): ok+=1
    print(f'真值: {ok}/{tot} {"✓" if ok==tot else "✗"}')
