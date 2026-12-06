"""4 轮 BM v4：临时寄存器复用（Q 优化）。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from bm4_final import mul4, or_chain, inv4, BA

def build_bm4_v4():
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
    T=[f'q{70+i}' for i in range(8)]
    gB=[f'q{78+i}' for i in range(4)]
    # 固定临时（全轮复用）
    DN='q82'; REPL='q83'; TMP='q84'
    MC='q95'; CD='q96'
    ba=BA(0)
    L=[]
    L += ['X q16','X q32','X q48','X q67']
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
        for k in (1,2):
            # m==k（近似：m[0]/m[1]）
            L.append(f'CX {Mb[0] if k==1 else Mb[1]} {MC}')
            L.append(f'CCX {DN} {MC} {CD}')
            for jj in range(4):
                L.append(f'CCX {CD} {B[0][jj]} {gB[jj]}')
            L += mul4(coef, gB, C[k], T, ba)
            for jj in range(4): L.append(f'HMR {gB[jj]} {ba.next()}')
            L.append(f'HMR {CD} {ba.next()}')
            L.append(f'HMR {MC} {ba.next()}')
        # replace（近似）
        L.append(f'X {Lb[0]}')
        L.append(f'CCX {DN} {Lb[0]} {REPL}')
        L.append(f'X {Lb[0]}')
        for k in range(4):
            for j in range(4):
                L.append(f'HMR {B[k][j]} {ba.next()}')
                L.append(f'CCX {REPL} {CBAK[k][j]} {TMP}')
                L.append(f'CX {TMP} {B[k][j]}')
                L.append(f'HMR {TMP} {ba.next()}')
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
    L=build_bm4_v4()
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'4 轮 BM v4（临时复用）: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}')
    print(f'  对比 v3: T=480, Q=146')
