"""B 的条件更新：B ← C_old（仅 replace 分支）。

实现：对 B 的每一位
  HMR B[j]                       清 0（0 T）
  CCX q_cond C_old[j] B[j]       条件复制（2 T，自建 CCCX）
  HMR 临时                       清（0 T）
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

def cond_copy_bit(src, dst, ctrl, t1, t2, b0=0):
    """dst ^= src（如果 ctrl）
    用 CCCX：t1 = ctrl & src; CX t1 dst
    t1 = ctrl & src 需要 1 个 CCX
    """
    return [
        f'HMR {dst} b{b0}',
        f'CCX {ctrl} {src} {t1}',
        f'CX {t1} {dst}',
        f'HMR {t1} b{b0+1}',
    ]

def b_update(Bbits, Cbits, ctrl, t1, b0=0):
    L=[]; bb=b0
    for j in range(len(Bbits)):
        L += cond_copy_bit(Cbits[j], Bbits[j], ctrl, t1, None, bb)
        bb += 2
    return L, bb

if __name__ == '__main__':
    B=['q0','q1','q2','q3']
    C=['q10','q11','q12','q13']
    ctrl='q20'
    t1='q21'
    L, bb = b_update(B, C, ctrl, t1)
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'B 条件更新（4 位）: {len(L)} 行, T={st.num_toffoli_like}')
    ok=0; tot=0
    for cv in range(16):
        for ctrlv in (0,1):
            tot+=1
            sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
            sim.use_same_registers_as(c)
            bits=[0]*30
            for j in range(4):
                bits[10+j]=(cv>>j)&1
                bits[20]=ctrlv
            sim.write_across_shots(km.array([km.q(i) for i in range(30)]),
                                   np.array([[bool(v) for v in bits]]).T)
            sim.do(c)
            gotB=sum(int(np.asarray(sim.read_across_shots(km.q(j)))[0])<<j for j in range(4))
            expB = cv if ctrlv else 0
            if gotB==expB: ok+=1
    print(f'真值: {ok}/{tot} ' + ('OK' if ok==tot else 'FAIL'))
