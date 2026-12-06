"""L 更新的正确实现：先算所有「(L==v) AND repl」条件，再统一改 L。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from bm4_final import BA
from bm4_exact import eq_const

def l_update_v2(Lb, repl, i, Lvals, ba, cond_base=300, bit_base=10):
    """L ← i+1-L（条件 repl），正确做法：先算所有条件，再改。"""
    L=[]
    # 阶段 1：算所有条件（不动 L）
    conds=[]
    for k,v in enumerate(Lvals):
        c1=f'q{cond_base+k*2}'
        c2=f'q{cond_base+k*2+1}'
        L += eq_const(Lb, v, c1, 'q399', ba)
        L.append(f'CCX {c1} {repl} {c2}')
        conds.append((c2, i+1-v))
        L.append(f'HMR {c1} b{bit_base+2*k}')
    # 阶段 2：统一清 L
    for j in range(len(Lb)):
        L.append(f'HMR {Lb[j]} b{bit_base+2*len(Lvals)+j}')
    # 阶段 3：按条件设位
    for c2, new in conds:
        for j in range(len(Lb)):
            if (new>>j)&1:
                L.append(f'CX {c2} {Lb[j]}')
    # 清理
    for c2, _ in conds:
        L.append(f'HMR {c2} b{bit_base+2*len(Lvals)+len(Lb)+(cond_base%10)}')
    return L

if __name__ == '__main__':
    Lb=['q0','q1','q2']
    repl='q10'
    ba=BA(0)
    L = l_update_v2(Lb, repl, 2, [0,1], ba)
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'L 更新 v2（i=2）: {len(L)} 行, T={st.num_toffoli_like}')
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
