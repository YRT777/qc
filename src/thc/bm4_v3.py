"""4 轮 BM v3：修正 B 更新（用 C_bak）。

寄存器（新增）：
  CBAK: q130..q145（4 系数 × 4 位）
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from bm4_final import mul4, or_chain, inv4, and_chain, BA, gm, ginv

def build_bm4_v3():
    S=[[f'q{4*k+i}' for i in range(4)] for k in range(4)]
    C=[[f'q{16+4*k+i}' for i in range(4)] for k in range(4)]
    B=[[f'q{32+4*k+i}' for i in range(4)] for k in range(4)]
    CBAK=[[f'q{130+4*k+i}' for i in range(4)] for k in range(4)]
    bR=[f'q{48+i}' for i in range(4)]
    D=[f'q{52+i}' for i in range(4)]
    coef=[f'q{56+i}' for i in range(4)]
    IB=[f'q{60+i}' for i in range(4)]
    Lb=[f'q{64+i}' for i in range(3)]
    Mb=[f'q{67+i}' for i in range(3)]
    T=[f'q{70+i}' for i in range(8)]
    gB=[f'q{78+i}' for i in range(4)]
    DN='q82'; REPL='q83'; TMP='q84'
    ba=BA(0)
    L=[]
    L += ['X q16','X q32','X q48']
    # 初始化 L=0, m=1（m[0]=1）
    L.append('X q67')

    for i in range(4):
        # 0) 存 C_bak（在 C 更新前）
        for k in range(4):
            for j in range(4):
                L.append(f'CX {C[k][j]} {CBAK[k][j]}')
        # 1) d
        for j in range(4): L.append(f'CX {S[i][j]} {D[j]}')
        if i>=1: L += mul4(C[1], S[i-1], D, T, ba)
        if i>=2: L += mul4(C[2], S[i-2], D, T, ba)
        # 2) d_nz
        L += or_chain(D, DN, TMP, ba)
        # 3) inv + coef
        L += inv4(bR, IB, TMP, 'q90', ba)
        L += mul4(D, IB, coef, T, ba)
        # 4) C 更新（条件 d_nz & m==k）
        for k in (1,2):
            mcond=f'q{95+i*2+k}'
            # m==k
            L += and_chain(Mb, mcond, TMP, ba) if False else []
            # 简化：用 m 的位近似（m==1 → m[0]，m==2 → m[1]）
            if k==1: L.append(f'CX {Mb[0]} {mcond}')
            else: L.append(f'CX {Mb[1]} {mcond}')
            cond=f'q{100+i*2+k}'
            L.append(f'CCX {DN} {mcond} {cond}')
            # 条件 mul4：C[k] ^= coef·B[0]
            for jj in range(4):
                L.append(f'CCX {cond} {B[0][jj]} {gB[jj]}')
            L += mul4(coef, gB, C[k], T, ba)
            for jj in range(4): L.append(f'HMR {gB[jj]} {ba.next()}')
            L.append(f'HMR {cond} {ba.next()}')
            L.append(f'HMR {mcond} {ba.next()}')
        # 5) replace = d_nz & (2L<=i) —— 简化：d_nz AND NOT(L位)
        #    i=0,1: 2L<=i 只对 L=0；简化用 NOT L[0]
        L.append(f'X {Lb[0]}')
        L.append(f'CCX {DN} {Lb[0]} {REPL}')
        L.append(f'X {Lb[0]}')
        # 6) B ← C_bak（条件 replace）
        for k in range(4):
            for j in range(4):
                L.append(f'HMR {B[k][j]} {ba.next()}')
                L.append(f'CCX {REPL} {CBAK[k][j]} {TMP}')
                L.append(f'CX {TMP} {B[k][j]}')
                L.append(f'HMR {TMP} {ba.next()}')
        # 7) 清 C_bak, D, coef, IB
        for k in range(4):
            for j in range(4):
                L.append(f'HMR {CBAK[k][j]} {ba.next()}')
        for j in range(4):
            L.append(f'HMR {D[j]} {ba.next()}')
            L.append(f'HMR {coef[j]} {ba.next()}')
            L.append(f'HMR {IB[j]} {ba.next()}')
        L.append(f'HMR {DN} {ba.next()}')
        L.append(f'HMR {REPL} {ba.next()}')
    return L

if __name__ == '__main__':
    L = build_bm4_v3()
    c = km.Circuit('\n'.join(L))
    st = c.operation_statistics()
    print(f'4 轮 BM v3（C_bak 版）: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}')
    print()
    print('⚠️ 本版仍有两处简化：')
    print('  1) m==k 用单位近似（Mb[0]/Mb[1]）')
    print('  2) replace 用 NOT L[0] 近似（应该精确的 2L<=i）')
    print('⇒ 但 B ← C_bak 已修正 ✅')
