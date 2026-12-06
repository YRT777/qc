"""L 更新的正确实现 v3：存 L_old，清 L，按条件设「新值(L==v 且 repl) 或 L_old(否则)」。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from bm4_final import BA
from bm4_exact import eq_const

def l_update_v3(Lb, Lold, repl, i, Lvals, ba, cbase=300, bb=10):
    """正确：先存 L_old，算条件，清 L，按条件设新值或恢复 L_old"""
    L=[]
    # 1) 存 L_old
    for j in range(len(Lb)):
        L.append(f'CX {Lb[j]} {Lold[j]}')
    # 2) 算「(L==v) AND repl」条件
    conds=[]
    for k,v in enumerate(Lvals):
        c1=f'q{cbase+2*k}'; c2=f'q{cbase+2*k+1}'
        L += eq_const(Lb, v, c1, 'q399', ba)
        L.append(f'CCX {c1} {repl} {c2}')
        conds.append((c2, i+1-v))
        L.append(f'HMR {c1} b{bb}'); bb+=1
    # 3) 算「NOT repl」= 不更新的条件
    notr=f'q{cbase+20}'
    L.append(f'X {notr}')
    L.append(f'CX {repl} {notr}')
    # 4) 清 L
    for j in range(len(Lb)):
        L.append(f'HMR {Lb[j]} b{bb}'); bb+=1
    # 5) 不更新时：L ← L_old
    for j in range(len(Lb)):
        L.append(f'CCX {notr} {Lold[j]} {Lb[j]}')
    # 6) 更新时：L ← 新值
    for c2, new in conds:
        for j in range(len(Lb)):
            if (new>>j)&1:
                L.append(f'CX {c2} {Lb[j]}')
    # 7) 清临时
    for c2,_ in conds: L.append(f'HMR {c2} b{bb}'); bb+=1
    L.append(f'HMR {notr} b{bb}'); bb+=1
    for j in range(len(Lold)): L.append(f'HMR {Lold[j]} b{bb}'); bb+=1
    return L

if __name__ == '__main__':
    Lb=['q0','q1','q2']; Lold=['q20','q21','q22']; repl='q10'
    ba=BA(0)
    L = l_update_v3(Lb, Lold, repl, 2, [0,1], ba)
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'L 更新 v3（i=2）: {len(L)} 行, T={st.num_toffoli_like}')
    ok=0; tot=0
    for v in (0,1):
        for r in (0,1):
            tot+=1
            sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
            sim.use_same_registers_as(c)
            bits=[(v>>j)&1 for j in range(3)]+[0]*400
            bits[10]=r
            sim.write_across_shots(km.array([km.q(j) for j in range(403)]),
                                   np.array([[bool(b) for b in bits]]).T)
            sim.do(c)
            got=sum(int(np.asarray(sim.read_across_shots(km.q(j)))[0])<<j for j in range(3))
            exp = (2+1-v) if r else v
            if got==exp: ok+=1
            else: print(f'  L={v}, repl={r}: got={got} exp={exp} ✗')
    print(f'真值: {ok}/{tot} ' + ('OK' if ok==tot else 'FAIL'))
