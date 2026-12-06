"""4 轮 BM v6：接 L/m 更新（完整版，用于正确性对比）。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from bm4_final import mul4, or_chain, inv4, BA
from bm4_exact import and_chain, eq_const
from lm_round3 import l_update_v3
from m_update3 import m_update

def build_v6():
    S=[[f'q{4*k+i}' for i in range(4)] for k in range(4)]
    C=[[f'q{16+4*k+i}' for i in range(4)] for k in range(4)]
    B=[[f'q{32+4*k+i}' for i in range(4)] for k in range(4)]
    CBAK=[[f'q{91+4*k+i}' for i in range(4)] for k in range(4)]
    bR=[f'q{48+i}' for i in range(4)]
    D=[f'q{52+i}' for i in range(4)]
    coef=[f'q{56+i}' for i in range(4)]
    IB=[f'q{60+i}' for i in range(4)]
    Lb=[f'q{64+i}' for i in range(3)]
    Mb=[f'q{67+i}' for i in range(3)]
    LOLD=[f'q{120+i}' for i in range(3)]
    MOLD=[f'q{123+i}' for i in range(3)]
    T=[f'q{70+i}' for i in range(8)]
    gB=[f'q{78+i}' for i in range(4)]
    DN='q82'; REPL='q83'; TMP='q84'
    MC='q107'; CD='q108'
    ba=BA(0)
    L=[]
    L += ['X q16','X q32','X q48','X q67']   # C[0]=B[0]=b=1, m[0]=1
    for i in range(4):
        for k in range(4):
            for j in range(4):
                L.append(f'CX {C[k][j]} {CBAK[k][j]}')
        for j in range(4): L.append(f'CX {S[i][j]} {D[j]}')
        if i>=1: L += mul4(C[1], S[i-1], D, T, ba)
        if i>=2: L += mul4(C[2], S[i-2], D, T, ba)
        L += or_chain(D, DN, TMP, ba)
        L += inv4(bR, IB, TMP, 'q90', ba)
        L += mul4(D, IB, coef, T, ba)
        # C 更新（m==k）
        for k in (1,2):
            L += eq_const(Mb, k, MC, TMP, ba)
            L.append(f'CCX {DN} {MC} {CD}')
            for jj in range(4):
                L.append(f'CCX {CD} {B[0][jj]} {gB[jj]}')
            L += mul4(coef, gB, C[k], T, ba)
            for jj in range(4): L.append(f'HMR {gB[jj]} {ba.next()}')
            L.append(f'HMR {CD} {ba.next()}')
            L.append(f'HMR {MC} {ba.next()}')
        # replace = d_nz AND (2L<=i)
        # i=0,1: L==0; i=2,3: L<=1
        if i<=1:
            L.append(f'X {Lb[0]}'); L.append(f'X {Lb[1]}'); L.append(f'X {Lb[2]}')
            L.append(f'CCX {Lb[0]} {Lb[1]} {TMP}')
            L.append(f'CCX {TMP} {Lb[2]} {MC}')
            L.append(f'HMR {TMP} {ba.next()}')
            L.append(f'X {Lb[0]}'); L.append(f'X {Lb[1]}'); L.append(f'X {Lb[2]}')
        else:
            L.append(f'X {Lb[1]}'); L.append(f'X {Lb[2]}')
            L.append(f'CCX {Lb[1]} {Lb[2]} {MC}')
            L.append(f'X {Lb[1]}'); L.append(f'X {Lb[2]}')
        L.append(f'CCX {DN} {MC} {REPL}')
        L.append(f'HMR {MC} {ba.next()}')
        # B ← C_bak
        for k in range(4):
            for j in range(4):
                L.append(f'HMR {B[k][j]} {ba.next()}')
                L.append(f'CCX {REPL} {CBAK[k][j]} {TMP}')
                L.append(f'CX {TMP} {B[k][j]}')
                L.append(f'HMR {TMP} {ba.next()}')
        # b ← d（条件 repl）
        for j in range(4):
            L.append(f'HMR {bR[j]} {ba.next()}')
            L.append(f'CCX {REPL} {D[j]} {TMP}')
            L.append(f'CX {TMP} {bR[j]}')
            L.append(f'HMR {TMP} {ba.next()}')
        # L 更新（条件 repl）
        L += l_update_v3(Lb, LOLD, REPL, i, list(range(0, i//2+1)), ba, cbase=300, bb=200)
        # m 更新（条件 repl）
        L += m_update(Mb, MOLD, REPL, ba, bb=250)
        # 清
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
    L=build_v6()
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'4 轮 BM v6（完整）: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}')
