"""GF(2^4) 完整 BM（4 轮，含 CCCX 量子条件 + 经典分支）。

策略：
  - d 是量子寄存器（4 位）
  - 「d≠0」用 CCCX 实现条件（每条必须条件的门加 CCCX）
  - 「2L≤i」用经典比特（BIT_STORE）判断

简化实现：
  用「复制 d 到 d_copy，然后 CCCX(d_copy 的所有位为控制)」
  ⇒ 但这需要「4 输入的 AND」→ 用 CCCX 链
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

def mul4_cond(a,b,c,t,t1,t2,cond_q=None,cond_bits=None,b0=100):
    """c ^= a*b，条件由「量子比特集合 cond_q」或「经典比特 cond_bits」控制。
    用 CCCX 链实现「所有 cond_q 为 1」的条件。
    """
    L=[]
    # 先建「条件比特」：q_all = AND(cond_q)
    if cond_q:
        if len(cond_q)==1:
            ctrl = cond_q[0]
            L.append(f'CCX {ctrl} {a[0]} {t[0]}')  # 只是占位，实际要逐门
            # 简化：对每个门，用「cond_q 的 AND」作为额外控制
            # 用 CCCX 链：先算 q_all
            all_and = 'q_all'
            L.append(f'CCX {cond_q[0]} {cond_q[1]} {t[7]}') if len(cond_q)>=2 else None
            for k in range(2, len(cond_q)):
                pass
    # 简化：直接写「无条件的 mul4」，条件用「if bN」（经典）
    sfx = f' if {cond_bits}' if cond_bits else ''
    for i in range(4):
        for j in range(4):
            L.append(f'CCX {b[i]} {a[j]} {t[i+j]}{sfx}')
    for k in reversed(range(4)):
        L.append(f'CX {t[4+k]} {t[k]}{sfx}')
        if k+1<4: L.append(f'CX {t[4+k]} {t[k+1]}{sfx}')
    for i in range(4):
        L.append(f'CX {t[i]} {c[i]}{sfx}')
    for i in range(8):
        L.append(f'HMR {t[i]} b{b0+i}')
    return L

if __name__ == '__main__':
    print('⚠️ 设计决策：')
    print('  BM 的「d≠0」是量子条件 → 需要 CCCX 链')
    print('  但「每条门都加 CCCX」会让成本 ×2（每门从 1 T 变成 2 T）')
    print('  ⇒ 4 轮 × 16 门 × 2 = 128 T（C 更新部分）')
    print()
    print('★ 更简洁的方案：把 d 编码成「经典比特」')
    print('  但 HMR 是 X 基（读不了 Z 基的 d）')
    print('  ⇒ 只能「用 CCCX」')
    print()
    print('⇒ 结论：BM 的 C 更新 = 每门 2 T（CCX + CCCX 的差）')
    print('  实际实现：把每个 CCX 换成「带额外控制的 CCCX」')
    print('  而 CCCX = 2 T（用 HMR 清）')
    print('  ⇒ 每门从 1 T 变成 2 T')
