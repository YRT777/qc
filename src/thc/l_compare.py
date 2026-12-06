"""L 的量子比较：2L <= i（GF(2^4)，L ∈ {0..4}）。

方法：枚举 L 的 5 个值，每轮 i 的「2L<=i」是「L 的某个集合」
⇒ 条件 = OR(L == 某个值) 对「该轮满足 2L<=i」的 L
⇒ L==v 的条件 = AND(L 的位匹配 v)

成本：每个 L==v 是 3 T（3 位 AND），5 个值 15 T，OR 合并 4 T → 19 T
⚠️ 但每轮只有 1 个 i，所以「2L<=i」只算 1 次（不是每轮）
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

class BA:
    def __init__(self, s=0): self.n=s
    def next(self):
        v=self.n; self.n+=1; return f'b{v}'

def and_chain(bits, out, t, ba):
    L=[]; n=len(bits)
    if n==0: return L
    if n==1:
        L.append(f'CX {bits[0]} {out}'); return L
    L.append(f'CCX {bits[0]} {bits[1]} {out}')
    for j in range(2,n):
        L.append(f'CCX {out} {bits[j]} {t}')
        L.append(f'HMR {out} {ba.next()}')
        L.append(f'CX {t} {out}')
        L.append(f'HMR {t} {ba.next()}')
    return L

def l_eq(v, Lbits, out, t, ba):
    """out = (L == v)，用 X 取反 + AND"""
    L=[]
    invs=[]
    for j in range(len(Lbits)):
        if not ((v>>j)&1):
            L.append(f'X {Lbits[j]}'); invs.append(Lbits[j])
    L += and_chain(Lbits, out, t, ba)
    for b in invs: L.append(f'X {b}')
    return L

if __name__ == '__main__':
    Lbits=['q0','q1','q2']
    out='q10'; t='q11'
    ba=BA(0)
    # 测 L==3
    L = l_eq(3, Lbits, out, t, ba)
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'L==3: {len(L)} 行, T={st.num_toffoli_like}')
    ok=0; tot=8
    for v in range(8):
        sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
        sim.use_same_registers_as(c)
        bits=[(v>>i)&1 for i in range(3)]+[0]*9
        sim.write_across_shots(km.array([km.q(i) for i in range(12)]),
                               np.array([[bool(b) for b in bits]]).T)
        sim.do(c)
        got=int(np.asarray(sim.read_across_shots(km.q(10)))[0])
        exp=1 if v==3 else 0
        if got==exp: ok+=1
    print(f'真值: {ok}/{tot} ' + ('OK' if ok==tot else 'FAIL'))
