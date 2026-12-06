"""7 分支的条件计算：每个分支 = 「d 模式的 AND」（带取反）。

d 模式 = 4 个 d_nz（每轮一个）
分支 k 覆盖的 d 模式集合 → 条件 = OR(这些模式)
每个模式 = AND(d_nz[i] 或 NOT d_nz[i]) → 用 X 门（0 T）+ AND 链
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from itertools import product

class BitAlloc:
    def __init__(self, start=0): self.n=start
    def next(self):
        v=self.n; self.n+=1; return f'b{v}'

def and_chain(inputs, out, t, ba):
    """out = AND(inputs)（out 初态 |0>），链式 + HMR"""
    L=[]
    if not inputs: return L
    if len(inputs)==1:
        L.append(f'CX {inputs[0]} {out}'); return L
    L.append(f'CCX {inputs[0]} {inputs[1]} {out}')
    for j in range(2, len(inputs)):
        L.append(f'CCX {out} {inputs[j]} {t}')
        L.append(f'HMR {out} {ba.next()}')
        L.append(f'CX {t} {out}')
        L.append(f'HMR {t} {ba.next()}')
    return L

def branch_conds(dnz, patterns, q_cond, t1, t2, ba):
    """为每个分支算条件（OR of ANDs）。
    dnz: 4 个 d_nz 量子比特
    patterns: 每个分支的 d 模式列表
    q_cond: 7 个条件量子比特
    """
    L=[]
    for k, pats in enumerate(patterns):
        # 对每个模式，算 AND（带取反）
        terms=[]   # 每个模式的临时比特
        for pi, pat in enumerate(pats):
            tmp = f'q{90+k*4+pi}'    # 临时量子比特（需预分配）
            # 取反的位：先 X
            invs=[]
            for i,v in enumerate(pat):
                if v==0:
                    L.append(f'X {dnz[i]}')
                    invs.append(dnz[i])
            L += and_chain(dnz, tmp, t1, ba)
            for i in invs:
                L.append(f'X {i}')   # 恢复
            terms.append(tmp)
        # OR 所有模式
        if len(terms)==1:
            L.append(f'CX {terms[0]} {q_cond[k]}')
        else:
            L += and_chain(terms, q_cond[k], t2, ba)   # 错：应该 OR
            # TODO: OR
    return L

if __name__ == '__main__':
    from bm7_branches import enum_trajectories
    traj = enum_trajectories(4)
    patterns = list(traj.values())
    print(f'{len(patterns)} 个分支，每个覆盖的模式数: {[len(p) for p in patterns]}')
    print()
    print('⚠️ 这个模块还没完成（OR 部分用错了 AND）')
    print('   ⇒ OR 要用 or_tree（增量法），不是 and_chain')
EOF
timeout 300 "$HOME/.workbuddy/binaries/python/versions/3.13.12/bin/python3" src/thc/branch_cond.py 2>&1 | tail -6