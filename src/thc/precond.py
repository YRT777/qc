"""预条件化输入：把条件吸收到操作数，验证成本。

方法：
  t1 = ctrl & b[i]        （4 个 CCX，4 T）
  C ^= coef · t1          （无条件 mul4，16 T）
  ⇒ 总 20 T，vs「每门加条件」的 64 T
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

class BA:
    def __init__(self, s=0): self.n=s
    def next(self):
        v=self.n; self.n+=1; return f'b{v}'

def mul4(a,b,c,t,ba):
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
        L.append(f'HMR {t[i]} {ba.next()}')
    return L

def mul4_precond(coef, B, C, ctrl, gated_B, t, ba):
    """条件 mul4：C ^= coef·B（仅 ctrl=1）
    1) gated_B[i] = ctrl & B[i]（4 CCX）
    2) C ^= coef · gated_B（16 T）
    3) 清 gated_B
    """
    L=[]
    for i in range(4):
        L.append(f'CCX {ctrl} {B[i]} {gated_B[i]}')
    L += mul4(coef, gated_B, C, t, ba)
    for i in range(4):
        L.append(f'HMR {gated_B[i]} {ba.next()}')
    return L

if __name__ == '__main__':
    coef=['q0','q1','q2','q3']
    B=['q10','q11','q12','q13']
    C=['q20','q21','q22','q23']
    ctrl='q30'
    gB=['q40','q41','q42','q43']
    T=['q50','q51','q52','q53','q54','q55','q56','q57']
    ba=BA(0)
    L = mul4_precond(coef, B, C, ctrl, gB, T, ba)
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'预条件化 mul4: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}')
    ok=0; tot=0
    import random
    random.seed(7)
    for _ in range(200):
        cv=random.randrange(16); bv=random.randrange(16); ctrlv=random.randrange(2)
        tot+=1
        sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
        sim.use_same_registers_as(c)
        bits=[0]*58
        for j in range(4):
            bits[j]=(cv>>j)&1
            bits[10+j]=(bv>>j)&1
            bits[30]=ctrlv
        sim.write_across_shots(km.array([km.q(i) for i in range(58)]),
                               np.array([[bool(v) for v in bits]]).T)
        sim.do(c)
        gotC=sum(int(np.asarray(sim.read_across_shots(km.q(20+j)))[0])<<j for j in range(4))
        expC = gm(cv,bv) if ctrlv else 0
        if gotC==expC: ok+=1
    print(f'真值: {ok}/{tot} ' + ('OK' if ok==tot else 'FAIL'))
