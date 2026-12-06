"""m 更新（最终版）：repl=1 → m=1；repl=0 → m=m_old+1。

正确电路：
  存 m_old（3 CX）
  notr = NOT repl
  清 m
  repl=1: m[0] ^= 1                    (CX repl m[0])
  repl=0: m = m_old + 1
    m[0] ^= m_old[0] ^ notr            （2 CX）
    c1 = notr & m_old[0]               （CCX）
    m[1] ^= m_old[1] ^ c1              （2 CX）
    c2 = c1 & m_old[1]                 （CCX）
    m[2] ^= m_old[2] ^ c2              （2 CX）
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from bm4_final import BA

def m_update(mb, mold, repl, ba, bb=0):
    L=[]
    for j in range(len(mb)):
        L.append(f'CX {mb[j]} {mold[j]}')
    notr='q400'
    L.append(f'X {notr}')
    L.append(f'CX {repl} {notr}')
    for j in range(len(mb)):
        L.append(f'HMR {mb[j]} b{bb}'); bb+=1
    # repl=1 → m=1
    L.append(f'CX {repl} {mb[0]}')
    # repl=0 → m = m_old + 1
    L.append(f'CCX {notr} {mold[0]} {mb[0]}')
    L.append(f'CX {notr} {mb[0]}')
    c1='q401'; c2='q402'
    L.append(f'CCX {notr} {mold[0]} {c1}')
    L.append(f'CCX {notr} {mold[1]} {mb[1]}')
    L.append(f'CX {c1} {mb[1]}')
    L.append(f'CCX {c1} {mold[1]} {c2}')
    L.append(f'CCX {notr} {mold[2]} {mb[2]}')
    L.append(f'CX {c2} {mb[2]}')
    # 清理
    for t in (c1,c2,notr):
        L.append(f'HMR {t} b{bb}'); bb+=1
    for j in range(len(mold)):
        L.append(f'HMR {mold[j]} b{bb}'); bb+=1
    return L

if __name__ == '__main__':
    mb=['q0','q1','q2']; mold=['q10','q11','q12']; repl='q5'
    ba=BA(0)
    L = m_update(mb, mold, repl, ba)
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'm 更新: {len(L)} 行, T={st.num_toffoli_like}')
    ok=0; tot=0
    for v in range(0,7):
        for r in (0,1):
            tot+=1
            sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
            sim.use_same_registers_as(c)
            bits=[(v>>j)&1 for j in range(3)]+[0]*5
            bits[5]=r
            bits += [0]*400
            sim.write_across_shots(km.array([km.q(j) for j in range(408)]),
                                   np.array([[bool(b) for b in bits]]).T)
            sim.do(c)
            got=sum(int(np.asarray(sim.read_across_shots(km.q(j)))[0])<<j for j in range(3))
            exp = 1 if r else v+1
            if got==exp: ok+=1
            else: print(f'  m={v}, repl={r}: got={got} exp={exp} ✗')
    print(f'真值: {ok}/{tot} ' + ('OK' if ok==tot else 'FAIL'))
