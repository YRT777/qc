"""GF(2^4) 求逆：查表 + 正确的多输入 AND（链式，独立临时）。"""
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

def and_multi(inputs, t_out, t_tmp, b0):
    """inputs 的 AND，结果在 t_out（初态 |0>），t_tmp 是另一个临时。
    ✅ 正确：链式累积，用 t_tmp 做中转，HMR 清。
    """
    L=[]; bb=b0
    if not inputs: return L, bb
    if len(inputs)==1:
        L.append(f'CX {inputs[0]} {t_out}')
        return L, bb
    # t_out = in0 & in1
    L.append(f'CCX {inputs[0]} {inputs[1]} {t_out}')
    # 之后每次：t_tmp = t_out & in_j，然后 t_out ^= t_tmp，再 HMR t_tmp + HMR t_out 交换？
    # 正确做法：t_tmp = t_out & in_j；CX t_tmp → t_out（t_out ^= t_tmp）；HMR t_tmp
    # ⚠️ 但 t_out ^= t_tmp 后 t_out = t_out XOR (t_out & in_j) = t_out & ~in_j（错！）
    # 正确：用「第三根」或者「先清 t_out 再写」
    # ✅ 正确：t_tmp = t_out & in_j；HMR t_out（清）；CX t_tmp → t_out；HMR t_tmp
    for j in range(2, len(inputs)):
        L.append(f'CCX {t_out} {inputs[j]} {t_tmp}')
        L.append(f'HMR {t_out} b{bb}'); bb+=1
        L.append(f'CX {t_tmp} {t_out}')
        L.append(f'HMR {t_tmp} b{bb}'); bb+=1
    return L, bb

if __name__ == '__main__':
    # 先验证 3 输入 AND
    a=[f'q{i}' for i in range(3)]
    out='q5'; tmp='q6'
    L, _ = and_multi(a, out, tmp, 0)
    # 末尾 HMR 清 out（验证用）
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'3 输入 AND: {len(L)} 行, T={st.num_toffoli_like}')
    ok=0; tot=8
    for v in range(8):
        sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
        sim.use_same_registers_as(c)
        bits=[(v>>i)&1 for i in range(3)]+[0,0,0]
        sim.write_across_shots(km.array([km.q(i) for i in range(6)]),
                               np.array([[bool(b) for b in bits]]).T)
        sim.do(c)
        got=int(np.asarray(sim.read_across_shots(km.q(5)))[0])
        exp=1 if v==7 else 0
        if got==exp: ok+=1
    print(f'真值: {ok}/{tot} {"✓" if ok==tot else "✗"}')
