"""b 的正确更新：先存 b_old，清，条件设新值（d）或恢复 b_old。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from bm4_v7 import BA

def b_update(bR, bold, d, repl, notr, ba, bb=0):
    """b ← (repl ? d : b_old)"""
    L=[]
    # 存 b_old
    for j in range(4):
        L.append(f'CX {bR[j]} {bold[j]}')
    # 清 b
    for j in range(4):
        L.append(f'HMR {bR[j]} b{bb}'); bb+=1
    # repl=0: b ← b_old
    for j in range(4):
        L.append(f'CCX {notr} {bold[j]} {bR[j]}')
    # repl=1: b ← d
    for j in range(4):
        L.append(f'CCX {repl} {d[j]} {bR[j]}')
    # 清
    for j in range(4):
        L.append(f'HMR {bold[j]} b{bb}'); bb+=1
    return L

if __name__ == '__main__':
    bR=['q0','q1','q2','q3']
    bold=['q10','q11','q12','q13']
    d=['q20','q21','q22','q23']
    repl='q30'
    ba=BA(0)
    L = b_update(bR, bold, d, repl, 'q31', ba)
    # 需要 notr
    c=km.Circuit('X q31\nCX q30 q31\n' + '\n'.join(L))
    st=c.operation_statistics()
    print(f'b 更新（修正版）: {len(L)+2} 行, T={st.num_toffoli_like}')
    ok=0; tot=0
    for bv in (0,2,5,15):
        for dv in (0,3,7,12):
            for r in (0,1):
                tot+=1
                sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
                sim.use_same_registers_as(c)
                bits=[0]*40
                for j in range(4):
                    bits[j]=(bv>>j)&1
                    bits[20+j]=(dv>>j)&1
                bits[30]=r
                sim.write_across_shots(km.array([km.q(j) for j in range(40)]),
                                       np.array([[bool(x) for x in bits]]).T)
                sim.do(c)
                got=sum(int(np.asarray(sim.read_across_shots(km.q(j)))[0])<<j for j in range(4))
                exp = dv if r else bv
                if got==exp: ok+=1
                else: print(f'  b={bv},d={dv},repl={r}: got={got} exp={exp} ✗')
    print(f'真值: {ok}/{tot} ' + ('OK' if ok==tot else 'FAIL'))
