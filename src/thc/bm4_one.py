"""只做 i=2 的一轮 discrepancy（单独验证）。"""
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

def mul4(a,b,c,t):
    L=[]
    for i in range(4):
        for j in range(4):
            L.append(f'CCX {b[i]} {a[j]} {t[i+j]}')
    for k in reversed(range(4)):
        L.append(f'CX {t[4+k]} {t[k]}')
        if k+1<4: L.append(f'CX {t[4+k]} {t[k+1]}')
    for i in range(4):
        L.append(f'CX {t[i]} {c[i]}')
    for i in range(8):
        L.append(f'HMR {t[i]} b{i}')
    return L

if __name__ == '__main__':
    S=[[f'q{4*k+i}' for i in range(4)] for k in range(4)]
    C=[[f'q{16+4*k+i}' for i in range(4)] for k in range(4)]
    D=[f'q{52+i}' for i in range(4)]
    T=[f'q{60+i}' for i in range(8)]
    L=[]
    # 只做 i=2：d = S[2] ^ C[1]·S[1] ^ C[2]·S[0]
    for j in range(4): L.append(f'CX {S[2][j]} {D[j]}')
    L += mul4(C[1], S[1], D, T)
    L += mul4(C[2], S[0], D, T)
    c = km.Circuit('\n'.join(L))
    st = c.operation_statistics()
    print(f'单轮 i=2 discrepancy: {len(L)} 行, T={st.num_toffoli_like}')
    ok=0; tot=0
    for c1 in range(16):
      for c2 in range(16):
        for s0 in range(16):
          for s1 in range(16):
            s2=0; tot+=1
            sim = km.Simulator(batch_size=1, debug_print=False, seed=1)
            sim.use_same_registers_as(c)
            bits=[0]*68
            for j in range(4):
                bits[20+j]=(c1>>j)&1
                bits[24+j]=(c2>>j)&1
                bits[j]=(s0>>j)&1
                bits[4+j]=(s1>>j)&1
            sim.write_across_shots(km.array([km.q(i) for i in range(68)]),
                                   np.array([[bool(v) for v in bits]]).T)
            sim.do(c)
            got=sum(int(np.asarray(sim.read_across_shots(km.q(52+j)))[0])<<j for j in range(4))
            exp = s2 ^ gm(c1,s1) ^ gm(c2,s0)
            if got==exp: ok+=1
            if tot>=400: break
          if tot>=400: break
        if tot>=400: break
      if tot>=400: break
    print(f'真值: {ok}/{tot} {"✓" if ok==tot else "✗"}')
