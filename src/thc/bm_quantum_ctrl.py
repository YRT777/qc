"""全量子 BM：L/m 也是量子寄存器，所有更新用 CCCX 条件。

这一版只做「1 轮」验证路线可行性。

寄存器（GF(2^4)）：
  S: q0..q15
  C: q16..q31（C[0]=1 固定）
  B: q32..q47
  b: q48..q51
  D: q52..q55
  DN: q56（d≠0）
  coef: q57..q60
  T: q61..q68
  临时: q69..q76

关键问题：L/m 做成量子寄存器后，「2L<=i」的比较需要「量子比较器」（很多门）。
⇒ 简化：GF(2^4) 只有 4 轮，可以「手工展开」每轮的 L/m 值（常数！）
⇒ 因为 L 的最大值是 2，m 最大是 2，4 轮内 L/m 的取值有限
"""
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

if __name__ == '__main__':
    # 枚举 4 轮 BM 的「L/m 轨迹」（所有可能的 d 非零模式 = 2^4 = 16 种）
    print('4 轮 BM 的 L/m 轨迹（16 种 d 模式）:')
    print('%-8s %-10s %-10s %-10s' % ('d 模式', 'L 轨迹', 'm 轨迹', '分支'))
    from itertools import product
    for pat in product([0,1], repeat=4):
        # pat[i] = 1 表示 d_i != 0
        L=0; m=1; traj_L=[]; traj_m=[]; br=[]
        for i in range(4):
            if pat[i]==0:
                m+=1; br.append('zero')
            elif 2*L <= i:
                L=i+1-L; m=1; br.append('replace')
            else:
                m+=1; br.append('retain')
            traj_L.append(L); traj_m.append(m)
        print('%-8s %-10s %-10s %-10s' % (''.join(map(str,pat)), traj_L, traj_m, br))
