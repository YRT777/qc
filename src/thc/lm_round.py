"""L/m 的逐轮更新（枚举法：值域小）。

L 更新（replace 时）：L ← i+1-L
  i=0: L=0 → 1
  i=1: L=0 → 2（2L<=1 只对 L=0，所以 L=0→2）
  i=2: L=0→3, L=1→2
  i=3: L=0→4, L=1→3

m 更新：
  replace: m ← 1
  否则: m ← m+1
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from bm4_final import BA
from bm4_exact import eq_const

def set_const(bits, val, ctrl, ba, b0=0):
    """条件设置：如果 ctrl，则 bits = val（先清再设）"""
    L=[]; bb=b0
    for j in range(len(bits)):
        L.append(f'HMR {bits[j]} b{bb}'); bb+=1
        if (val>>j)&1:
            L.append(f'CX {ctrl} {bits[j]}')
    return L, bb

def l_update(Lb, repl, i, Lvals_before, ba):
    """L ← i+1-L（条件 replace）。
    Lvals_before: 可能的 L 值列表（决定要枚举几个条件）
    做法：对每个可能的 L 值 v，条件=L==v，动作=set L to (i+1-v)
    """
    L=[]
    for v in Lvals_before:
        new = i+1-v
        if new < 0 or new > 7: continue
        # 条件：L==v
        cond=f'q300'
        L += eq_const(Lb, v, cond, 'q301', ba)
        # 合成：cond AND repl
        cond2=f'q302'
        L.append(f'CCX {cond} {repl} {cond2}')
        # 设置 L = new（条件 cond2）
        sub, _ = set_const(Lb, new, cond2, ba, 10)
        L += sub
        L.append(f'HMR {cond2} b50')
        L.append(f'HMR {cond} b51')
    return L

if __name__ == '__main__':
    # 验证 i=2 时 L=0/1 的更新
    Lb=['q0','q1','q2']
    repl='q10'
    ba=BA(0)
    L = l_update(Lb, repl, 2, [0,1], ba)
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'L 更新（i=2）: {len(L)} 行, T={st.num_toffoli_like}')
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
