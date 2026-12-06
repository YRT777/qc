"""1 轮 BM 电路（i=0），验证「条件 C 更新」的端到端正确性。

期望：C[0] = 1 XOR (s0≠0 ? s0 : 0)
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

class BA:
    def __init__(self, s=0): self.n=s
    def next(self):
        v=self.n; self.n+=1; return f'b{v}'

if __name__ == '__main__':
    # 寄存器：S[0]=q0..q3, C[0]=q4, DN=q5, gB=q6..q9, C=[q4,q10,q11,q12]
    S0=[f'q{i}' for i in range(4)]
    C0='q4'
    DN='q5'
    gB=[f'q{6+i}' for i in range(4)]
    B0='q20'      # B[0]=1（固定）
    ba=BA(0)
    L=[]
    # 1) C[0] 初值 = 1
    L.append('X q4')
    # 2) d_nz = OR(S[0])：S[0] 是 4 位
    #    但 d = S[0]（i=0 时无 C 项）→ d_nz = OR(S[0])
    # 用增量 OR
    L.append(f'CX {S0[0]} {DN}')
    for j in range(1,4):
        L.append(f'CCX {DN} {S0[j]} q30')
        L.append(f'CX {S0[j]} {DN}')
        L.append(f'CX q30 {DN}')
        L.append(f'HMR q30 {ba.next()}')
    # 3) gated_s0 = d_nz ? S[0] : 0
    for i in range(4):
        L.append(f'CCX {DN} {S0[i]} {gB[i]}')
    # 4) C[0] ^= gated_s0[0]（因为 B[0]=1，只有 gated_s0 的 bit0 影响 C[0]？不对）
    # ⚠️ 这里 coef·B[0] 的乘法：coef = d（4 位）× B[0]（1 位）→ 4 位结果
    # 但 C[0] 是 1 位（GF(2^4) 的系数是 4 位！）
    # ⇒ 我的寄存器规划错了：C[0] 应该是 4 位（q4..q7）
    print('⚠️ 寄存器规划错误：C[0] 应该是 4 位（不是 1 位）')
    print('   ⇒ 重新设计：C[0]=q4..q7, C[1]=q8..q11, ...')
    print()
    print('⇒ 这个发现很重要：GF(2^4) 的每个系数是 4 位')
    print('   ⇒ C 的 4 个系数 = 16 位（不是 4 位）')
    print('   ⇒ 我之前的部分实现可能有类似的错（需要检查）')
