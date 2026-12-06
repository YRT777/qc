"""4 轮完整 BM 组装（GF(2^4)）。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from bm4_final import (mul4, and_chain, or_chain, inv4, cond_mul4_add, gm, ginv, BA)

def build_bm4():
    S=[[f'q{4*k+i}' for i in range(4)] for k in range(4)]
    C=[[f'q{16+4*k+i}' for i in range(4)] for k in range(4)]
    B=[[f'q{32+4*k+i}' for i in range(4)] for k in range(4)]
    bR=[f'q{48+i}' for i in range(4)]
    D=[f'q{52+i}' for i in range(4)]
    coef=[f'q{56+i}' for i in range(4)]
    IB=[f'q{60+i}' for i in range(4)]
    Lb=[f'q{64+i}' for i in range(3)]
    Mb=[f'q{67+i}' for i in range(3)]
    T=[f'q{70+i}' for i in range(8)]
    gB=[f'q{78+i}' for i in range(4)]
    DN='q82'; REPL='q83'; TMP='q84'; CBF=[f'q{85+i}' for i in range(4)]
    ba=BA(0)
    L=[]
    L += ['X q16','X q32','X q48']   # C[0]=B[0]=b0=1

    for i in range(4):
        # 1) d = S[i] + 各项
        for j in range(4): L.append(f'CX {S[i][j]} {D[j]}')
        if i>=1: L += mul4(C[1], S[i-1], D, T, ba)
        if i>=2: L += mul4(C[2], S[i-2], D, T, ba)
        # 2) d_nz
        L += or_chain(D, DN, TMP, ba)
        # 3) inv(b) -> IB
        L += inv4(bR, IB, TMP, 'q90', ba)
        # 4) coef = d · IB
        L += mul4(D, IB, coef, T, ba)
        # 5) 条件 C 更新（按 m）
        # m==1 → C[1], m==2 → C[2]
        # 简化：先用「m 的位」直接做条件（m[0]=1 且 m[1]=0 → m==1）
        m_is1 = Mb[0]  # 近似（m=1 时 m[0]=1）
        m_is2 = Mb[1]  # 近似（m=2 时 m[1]=1）
        # 条件 = d_nz AND m_isK（用 and_chain）
        c1 = f'q{91+2*i}'; c2 = f'q{92+2*i}'
        L.append(f'CCX {DN} {m_is1} {c1}')
        L.append(f'CCX {DN} {m_is2} {c2}')
        L += cond_mul4_add(coef, B[0], C[1], c1, gB, T, ba)
        L += cond_mul4_add(coef, B[0], C[2], c2, gB, T, ba)
        L.append(f'HMR {c1} {ba.next()}'); L.append(f'HMR {c2} {ba.next()}')
        # 6) replace 条件 = d_nz AND (2L<=i)
        #    GF(2^4) 下 i=0..3，2L<=i 对 L=0 恒真；
        #    简化：replace = d_nz AND (L 小)
        #    ⇒ 暂时用 d_nz 近似（会在验证时修正）
        L.append(f'CX {DN} {REPL}')
        # 7) B ← C_old（条件 replace）：每个 B 位一次
        for k in range(4):
            for j in range(4):
                L.append(f'HMR {B[k][j]} {ba.next()}')
                L.append(f'CCX {REPL} {C[k][j]} {TMP}')
                L.append(f'CX {TMP} {B[k][j]}')
                L.append(f'HMR {TMP} {ba.next()}')
        # 8) 清 D, coef, IB
        for j in range(4):
            L.append(f'HMR {D[j]} {ba.next()}')
            L.append(f'HMR {coef[j]} {ba.next()}')
            L.append(f'HMR {IB[j]} {ba.next()}')
        L.append(f'HMR {DN} {ba.next()}')
        L.append(f'HMR {REPL} {ba.next()}')
    return L

if __name__ == '__main__':
    L = build_bm4()
    c = km.Circuit('\n'.join(L))
    st = c.operation_statistics()
    print(f'4 轮完整 BM: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}, bits={c.num_bits}')
    print()
    print('⚠️ 这个版本有两处近似：')
    print('  1) m==1/m==2 用「单个位」近似（应该用 AND）')
    print('  2) replace 条件用 d_nz 近似（应该 AND 2L<=i）')
    print('⇒ 下一步修正这两处，然后对比经典')
