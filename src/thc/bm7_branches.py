"""4 轮 BM，7 个分支（L/m/C/B/b 全量子化）。

关键洞察：
  - L/m 是量子比特 → 「条件设置位」= CX（0 T！）
  - 分支条件 = d 模式的 AND（每个 3 T）
  - C/B 更新 = CCCX（每门 2 T）

7 种 L 轨迹（以 4 轮为例）：
  B0: [0,0,0,0]  d=0000
  B1: [0,0,0,4]  d=0001
  B2: [0,0,3,3]  d=0010,0011
  B3: [0,2,2,2]  d=0100..0111
  B4: [1,1,1,1]  d=1000,1100
  B5: [1,1,1,3]  d=1001,1101
  B6: [1,1,2,2]  d=1010..1111
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np
from itertools import product

PRIM=0b10011
def gm(a,b):
    r=0
    while b:
        if b&1: r^=a
        b>>=1; a<<=1
        if a&0x10: a^=PRIM
    return r&0xF

def enum_trajectories(n=4):
    """返回 {L_traj: [d_patterns]}"""
    out = {}
    for pat in product([0,1], repeat=n):
        L=0; m=1; traj=[]
        for i in range(n):
            if pat[i]==0: m+=1
            elif 2*L <= i: L=i+1-L; m=1
            else: m+=1
            traj.append(L)
        out.setdefault(tuple(traj), []).append(pat)
    return out

if __name__ == '__main__':
    traj = enum_trajectories(4)
    print(f'4 轮：{len(traj)} 种 L 轨迹')
    for L, pats in traj.items():
        print(f'  L={L}: {len(pats)} 个 d 模式 → {pats[:4]}{"..." if len(pats)>4 else ""}')
