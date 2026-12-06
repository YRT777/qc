"""L/m 的条件更新（纯 CX/HMR，0 T）。

结构：给定 7 个分支条件 q_cond[0..6]（量子比特），以及每分支的 L/m 值：
  对每个 L 位 j：
    HMR L[j]                         清（0 T）
    for k in 0..6: CX q_cond[k] L[j]  如果分支 k 的 L 的 bit j 是 1（0 T）
⇒ 全部 0 T！

⚠️ 前提：q_cond 恰好一个为 1（互斥完备）
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

def lm_update(Lbits, mbits, q_cond, Lvals, mvals, b0=200):
    """条件更新 L/m。
    Lbits: L 的 3 个量子比特
    q_cond: 7 个分支条件量子比特
    Lvals: 7 个分支的 L 值（0..4）
    """
    L=[]; bb=b0
    for j in range(len(Lbits)):
        L.append(f'HMR {Lbits[j]} b{bb}'); bb+=1
        for k in range(len(q_cond)):
            if (Lvals[k]>>j)&1:
                L.append(f'CX {q_cond[k]} {Lbits[j]}')
    for j in range(len(mbits)):
        L.append(f'HMR {mbits[j]} b{bb}'); bb+=1
        for k in range(len(q_cond)):
            if (mvals[k]>>j)&1:
                L.append(f'CX {q_cond[k]} {mbits[j]}')
    return L, bb

if __name__ == '__main__':
    # 7 个分支的 L 值（取最终值，即 4 轮结束时的 L）
    Lvals = [0, 4, 3, 2, 1, 3, 2]
    mvals = [5, 1, 2, 3, 4, 1, 2]
    Lbits=['q80','q81','q82']
    mbits=['q83','q84','q85']
    q_cond=[f'q{90+k}' for k in range(7)]
    L, bb = lm_update(Lbits, mbits, q_cond, Lvals, mvals)
    c = km.Circuit('\n'.join(L))
    st = c.operation_statistics()
    print(f'L/m 更新: {len(L)} 行, T={st.num_toffoli_like}')
    print()
    # 验证：对每个 k，q_cond[k]=1，其他 0 → L=Lvals[k], m=mvals[k]
    ok=0; tot=7
    for k in range(7):
        sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
        sim.use_same_registers_as(c)
        bits=[0]*100
        bits[90+k]=1
        sim.write_across_shots(km.array([km.q(i) for i in range(100)]),
                               np.array([[bool(v) for v in bits]]).T)
        sim.do(c)
        gotL=sum(int(np.asarray(sim.read_across_shots(km.q(80+j)))[0])<<j for j in range(3))
        gotm=sum(int(np.asarray(sim.read_across_shots(km.q(83+j)))[0])<<j for j in range(3))
        if gotL==Lvals[k] and gotm==mvals[k]: ok+=1
        else: print(f'  k={k}: L={gotL}(exp {Lvals[k]}), m={gotm}(exp {mvals[k]}) ✗')
    print(f'7 分支的 L/m 更新: {ok}/{tot} ' + ('OK' if ok==tot else 'FAIL'))
