"""GF(2^4) BM 的条件 C 更新（用 `CCX ... if bN` 经典条件）。

关键发现：`CCX q0 q1 q2 if b0` 的 T 仍是 1（条件免费）。

结构（一轮）：
  d = discrepancy（已有）
  coef = d/b（这里简化：假设 b=1，coef=d）
  C[j+m] ^= coef·B[j]（条件：d≠0）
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

def mul4_cond(a, b, c, t, cond=None):
    """c ^= a*b（t 是临时，HMR 清；cond 是经典条件）"""
    L=[]
    sfx = f' if {cond}' if cond else ''
    for i in range(4):
        for j in range(4):
            L.append(f'CCX {b[i]} {a[j]} {t[i+j]}{sfx}')
    for k in reversed(range(4)):
        L.append(f'CX {t[4+k]} {t[k]}{sfx}')
        if k+1<4: L.append(f'CX {t[4+k]} {t[k+1]}{sfx}')
    for i in range(4):
        L.append(f'CX {t[i]} {c[i]}{sfx}')
    for i in range(8):
        L.append(f'HMR {t[i]} b{i}')
    return L

if __name__ == '__main__':
    # 验证：条件=False 时 C 不变；条件=True 时 C ^= a*b
    S0=[f'q{i}' for i in range(4)]
    C1=[f'q{20+i}' for i in range(4)]
    CC=[f'q{24+i}' for i in range(4)]     # C[2]，目标
    T=[f'q{60+i}' for i in range(8)]
    # 条件：b0（经典比特）
    L = ['BIT_STORE0 b0']    # b0 = 0
    L += mul4_cond(C1, S0, CC, T, cond='b0')
    c = km.Circuit('\n'.join(L))
    st = c.operation_statistics()
    print(f'条件乘加: {len(L)} 行, T={st.num_toffoli_like}')
    # 条件=0：C 不变
    ok=0; tot=0
    for a in range(16):
        for b in range(16):
            tot+=1
            sim = km.Simulator(batch_size=1, debug_print=False, seed=1)
            sim.use_same_registers_as(c)
            bits=[0]*68
            for i in range(4):
                bits[20+i]=(a>>i)&1
                bits[i]=(b>>i)&1
            sim.write_across_shots(km.array([km.q(i) for i in range(68)]),
                                   np.array([[bool(v) for v in bits]]).T)
            sim.do(c)
            got=sum(int(np.asarray(sim.read_across_shots(km.q(24+i)))[0])<<i for i in range(4))
            if got==0: ok+=1    # 条件=0，C 应该保持 0
    print(f'条件=0 时 C 不变: {ok}/{tot} {"✓" if ok==tot else "✗"}')
    # 条件=1：C = a*b
    L2 = ['BIT_STORE1 b0']
    L2 += mul4_cond(C1, S0, CC, T, cond='b0')
    c2 = km.Circuit('\n'.join(L2))
    ok=0; tot=0
    for a in range(16):
        for b in range(16):
            tot+=1
            sim = km.Simulator(batch_size=1, debug_print=False, seed=1)
            sim.use_same_registers_as(c2)
            bits=[0]*68
            for i in range(4):
                bits[20+i]=(a>>i)&1
                bits[i]=(b>>i)&1
            sim.write_across_shots(km.array([km.q(i) for i in range(68)]),
                                   np.array([[bool(v) for v in bits]]).T)
            sim.do(c2)
            got=sum(int(np.asarray(sim.read_across_shots(km.q(24+i)))[0])<<i for i in range(4))
            if got==gm(a,b): ok+=1
    print(f'条件=1 时 C=a*b: {ok}/{tot} {"✓" if ok==tot else "✗"}')
