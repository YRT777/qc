"""把 v(x) 写成 {1, q_i, q_i&q_j} 的 GF(2) 线性组合。"""
import sys, itertools
import numpy as np
sys.path.insert(0,'experiments/own_decomp')
from wires import state_at

def to_int(mask):
    # bool 数组 -> Python 大整数（按样本位打包）
    return int(''.join('1' if b else '0' for b in mask[::-1]), 2)

def solve(timepoints, n=1500, stop0=20657):
    xs=np.random.default_rng(2).integers(1,3133453,n)
    v=state_at(stop0, xs)[34]
    tgt=to_int(v.astype(bool))
    for t in timepoints:
        W=state_at(t, xs)
        names=[('one',None)]+[(q,None) for q in range(36)]+[(a,b) for a,b in itertools.combinations(range(36),2)]
        basis=[]
        for nm in names:
            if nm[0]=='one': m=np.ones(n,dtype=bool)
            elif nm[1] is None: m=W[nm[0]].astype(bool)
            else: m=(W[nm[0]].astype(bool)) & (W[nm[1]].astype(bool))
            basis.append(to_int(m))
        # 高斯消元：对每个基向量约化，记录组合
        piv={}   # 最高位 -> (向量, 组合位掩码)
        for k,vec in enumerate(basis):
            x=vec; comb=1<<k
            while x:
                top=x.bit_length()-1
                if top in piv:
                    px,pcombo=piv[top]; x^=px; comb^=pcombo
                else:
                    piv[top]=(x,comb); break
        # 约化目标
        x=tgt; comb=0
        while x:
            top=x.bit_length()-1
            if top in piv:
                px,pcombo=piv[top]; x^=px; comb^=pcombo
            else: break
        if x==0:
            terms=[names[k] for k in range(len(names)) if (comb>>k)&1]
            return t, terms
    return None, None

if __name__=='__main__':
    t,terms=solve([20960,21000,22000,24000,28000,32000,35000])
    print('时刻', t)
    if terms:
        print('项数', len(terms))
        for x in terms[:12]: print('  ', x)
    else: print('无解')
