"""4 轮 BM v7：编号全局统一（用 QAlloc 分配器），用于正确性对比。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

PRIM=0b10011
def gm(a,b):
    r=0
    while b:
        if b&1: r^=a
        b>>=1; a<<=1
        if a&0x10: a^=PRIM
    return r&0xF
def ginv(v):
    if v==0: return 0
    r=1
    for _ in range(14): r=gm(r,v)
    return r

class QA:
    """量子比特分配器：从 200 开始（0..199 预留给固定寄存器）"""
    def __init__(self, start=200): self.n=start
    def block(self, k):
        b=[f'q{self.n+i}' for i in range(k)]
        self.n += k
        return b
    def one(self):
        v=f'q{self.n}'; self.n+=1; return v

class BA:
    def __init__(self, s=0): self.n=s
    def next(self):
        v=self.n; self.n+=1; return f'b{v}'

def mul4(a,b,c,t,ba):
    L=[]
    for i in range(4):
        for j in range(4):
            L.append(f'CCX {b[i]} {a[j]} {t[i+j]}')
    for k in reversed(range(4)):
        L.append(f'CX {t[4+k]} {t[k]}')
        if k+1<4: L.append(f'CX {t[4+k]} {t[k+1]}')
    for i in range(4):
        L.append(f'CX {t[i]} {c[i]}')
    for i in range(8):
        L.append(f'HMR {t[i]} {ba.next()}')
    return L

def or_chain(bits,out,t,ba):
    L=[]; n=len(bits)
    if n==0: return L
    if n==1:
        L.append(f'CX {bits[0]} {out}'); return L
    L.append(f'CX {bits[0]} {out}')
    for j in range(1,n):
        L.append(f'CCX {out} {bits[j]} {t}')
        L.append(f'CX {bits[j]} {out}')
        L.append(f'CX {t} {out}')
        L.append(f'HMR {t} {ba.next()}')
    return L

def and_chain(bits,out,t,ba):
    L=[]; n=len(bits)
    if n==0: return L
    if n==1:
        L.append(f'CX {bits[0]} {out}'); return L
    L.append(f'CCX {bits[0]} {bits[1]} {out}')
    for j in range(2,n):
        L.append(f'CCX {out} {bits[j]} {t}')
        L.append(f'HMR {out} {ba.next()}')
        L.append(f'CX {t} {out}')
        L.append(f'HMR {t} {ba.next()}')
    return L

def inv4(x,y,t1,t2,ba):
    def anf(bits):
        n=len(bits); a=bits[:]
        for i in range(4):
            for k in range(n):
                if (k>>i)&1: a[k]^=a[k^(1<<i)]
        return a
    L=[]
    for b in range(4):
        truth=[(ginv(v)>>b)&1 for v in range(16)]
        co=anf(truth)
        for k in range(16):
            if not co[k]: continue
            cl=[x[i] for i in range(4) if (k>>i)&1]
            if len(cl)==0: L.append(f'X {y[b]}')
            elif len(cl)==1: L.append(f'CX {cl[0]} {y[b]}')
            elif len(cl)==2: L.append(f'CCX {cl[0]} {cl[1]} {y[b]}')
            else:
                L += and_chain(cl,t1,t2,ba)
                L.append(f'CX {t1} {y[b]}')
                L.append(f'HMR {t1} {ba.next()}')
    return L

def eq_const(bits, val, out, t, ba):
    L=[]; invs=[]
    for j in range(len(bits)):
        if not ((val>>j)&1):
            L.append(f'X {bits[j]}'); invs.append(bits[j])
    L += and_chain(bits, out, t, ba)
    for b in invs: L.append(f'X {b}')
    return L

def build_v7():   # v8: b 更新修正
    qa=QA(200); ba=BA(0)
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
    DN='q82'; TMP='q84'
    # 全部分配器临时
    REPL=qa.one(); MC=qa.one(); CD=qa.one()
    LVALS=qa.block(6); MV=qa.block(3)
    NOTR=qa.one(); C1=qa.one(); C2=qa.one()
    L=[]
    L += ['X q16','X q32','X q48','X q67']
    BBACK=[[qa.one() for _ in range(4)] for _ in range(4)]
    for i in range(4):
        for k in range(4):
            for j in range(4):
                L.append(f'CX {C[k][j]} {CBAK[k][j]}')
                L.append(f'CX {B[k][j]} {BBACK[k][j]}')
        for j in range(4): L.append(f'CX {S[i][j]} {D[j]}')
        if i>=1: L += mul4(C[1], S[i-1], D, T, ba)
        if i>=2: L += mul4(C[2], S[i-2], D, T, ba)
        L += or_chain(D, DN, TMP, ba)
        L += inv4(bR, IB, TMP, qa.one(), ba)
        L += mul4(D, IB, coef, T, ba)
        for k in (1,2,3):
            L += eq_const(Mb, k, MC, qa.one(), ba)
            L.append(f'CCX {DN} {MC} {CD}')
            for jj in range(4):
                L.append(f'CCX {CD} {B[0][jj]} {gB[jj]}')
            L += mul4(coef, gB, C[k], T, ba)
            for jj in range(4): L.append(f'HMR {gB[jj]} {ba.next()}')
            # j=1 项：C[k+1] ^= coef·B[1]（同一条件）
            if k + 1 < 4:
                gB2=[qa.one() for _ in range(4)]
                for jj in range(4):
                    L.append(f'CCX {CD} {B[1][jj]} {gB2[jj]}')
                L += mul4(coef, gB2, C[k+1], T, ba)
                for jj in range(4): L.append(f'HMR {gB2[jj]} {ba.next()}')
            L.append(f'HMR {CD} {ba.next()}')
            L.append(f'HMR {MC} {ba.next()}')
        # replace
        if i<=1:
            for b in Lb: L.append(f'X {b}')
            L.append(f'CCX {Lb[0]} {Lb[1]} {TMP}')
            L.append(f'CCX {TMP} {Lb[2]} {MC}')
            L.append(f'HMR {TMP} {ba.next()}')
            for b in Lb: L.append(f'X {b}')
        else:
            L.append(f'X {Lb[1]}'); L.append(f'X {Lb[2]}')
            L.append(f'CCX {Lb[1]} {Lb[2]} {MC}')
            L.append(f'X {Lb[1]}'); L.append(f'X {Lb[2]}')
        L.append(f'CCX {DN} {MC} {REPL}')
        L.append(f'HMR {MC} {ba.next()}')
        L.append(f'X {NOTR}')
        L.append(f'CX {REPL} {NOTR}')
        # B ← C_bak
        for k in range(4):
            for j in range(4):
                t1=qa.one(); t2=qa.one()
                L.append(f'CX {BBACK[k][j]} {t1}')
                L.append(f'CX {CBAK[k][j]} {t1}')      # t1 = BBACK ^ CBAK
                L.append(f'CCX {REPL} {t1} {t2}')      # t2 = REPL · t1
                L.append(f'CX {t2} {B[k][j]}')         # B ^= t2（B 保持 BBACK，只翻差异）
                L.append(f'HMR {t1} {ba.next()}')
                L.append(f'HMR {t2} {ba.next()}')
                L.append(f'HMR {TMP} {ba.next()}')
        # b ← (repl ? d : b_old)  —— 正确版
        BOLD=[f'q{140+j}' for j in range(4)]
        for j in range(4):
            L.append(f'CX {bR[j]} {BOLD[j]}')
        for j in range(4):
            L.append(f'HMR {bR[j]} {ba.next()}')
        for j in range(4):
            L.append(f'CCX {NOTR} {BOLD[j]} {bR[j]}')
        for j in range(4):
            L.append(f'CCX {REPL} {D[j]} {bR[j]}')
        for j in range(4):
            L.append(f'HMR {BOLD[j]} {ba.next()}')
        # L ← i+1-L（条件 repl）
        for j in range(3): L.append(f'CX {Lb[j]} {LOLD[j]}')
        lvals=[v for v in range(8) if 2*v<=i]
        conds=[]
        for kk,v in enumerate(lvals):
            c1=qa.one(); c2=qa.one()
            L += eq_const(Lb, v, c1, TMP, ba)
            L.append(f'CCX {c1} {REPL} {c2}')
            conds.append((c2, i+1-v))
            L.append(f'HMR {c1} {ba.next()}')
        for j in range(3): L.append(f'HMR {Lb[j]} {ba.next()}')
        for j in range(3):
            L.append(f'CCX {NOTR} {LOLD[j]} {Lb[j]}')
        for c2, new in conds:
            for j in range(3):
                if (new>>j)&1: L.append(f'CX {c2} {Lb[j]}')
        for c2,_ in conds: L.append(f'HMR {c2} {ba.next()}')
        for j in range(3): L.append(f'HMR {LOLD[j]} {ba.next()}')
        # m 更新
        for j in range(3): L.append(f'CX {Mb[j]} {MOLD[j]}')
        for j in range(3): L.append(f'HMR {Mb[j]} {ba.next()}')
        L.append(f'CX {REPL} {Mb[0]}')
        L.append(f'CCX {NOTR} {MOLD[0]} {Mb[0]}')
        L.append(f'CX {NOTR} {Mb[0]}')
        L.append(f'CCX {NOTR} {MOLD[0]} {C1}')
        L.append(f'CCX {NOTR} {MOLD[1]} {Mb[1]}')
        L.append(f'CX {C1} {Mb[1]}')
        L.append(f'CCX {C1} {MOLD[1]} {C2}')
        L.append(f'CCX {NOTR} {MOLD[2]} {Mb[2]}')
        L.append(f'CX {C2} {Mb[2]}')
        L.append(f'HMR {C1} {ba.next()}'); L.append(f'HMR {C2} {ba.next()}')
        L.append(f'HMR {NOTR} {ba.next()}')
        for j in range(3): L.append(f'HMR {MOLD[j]} {ba.next()}')
        # 清
        for k in range(4):
            for j in range(4): L.append(f'HMR {CBAK[k][j]} {ba.next()}')
        for j in range(4):
            L.append(f'HMR {D[j]} {ba.next()}')
            L.append(f'HMR {coef[j]} {ba.next()}')
            L.append(f'HMR {IB[j]} {ba.next()}')
        L.append(f'HMR {DN} {ba.next()}')
        L.append(f'HMR {REPL} {ba.next()}')
    return L

if __name__ == '__main__':
    L=build_v7()
    c=km.Circuit('\n'.join(L))
    st=c.operation_statistics()
    print(f'v7（统一分配器）: {len(L)} 行, T={st.num_toffoli_like}, Q={c.num_qubits}')
