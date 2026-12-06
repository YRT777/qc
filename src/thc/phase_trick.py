"""相位-only 的数学基础验证（GF(2^4) 玩具）。

核心恒等式：popcount(e & M) = Tr(e · c_M)
  ⇒ phase = Σ_j Tr(e_j·c_Mj) = Tr(Σ_j e_j·c_Mj)      （trace 线性）

意义：
  - 原来：每个错误位置 j 都要 materialize 出 e_j（12 位），再算 popcount
  - 现在：只需要「累加 Σ_j e_j·c_Mj」（一个 GF 元素），最后一次 trace
  ⇒ 省掉「每个位置的 popcount 电路」（12 个 AND + XOR 树）
"""
import numpy as np
from rs_toy import gf_mul, gf_pow, gf_inv, rs_encode, rs_decode, N, K, NSYM

# GF(2^4) 的 trace
def trace4(x):
    v = 0; y = x
    for _ in range(4):
        v ^= (y & 1)
        y = gf_mul(y, y)
    return v

def find_c4(M):
    """找 c 使 popcount(e&M) = trace4(e·c) 对所有 e 成立"""
    rows=[]; rhs=[]
    for i in range(4):
        e = 1<<i
        row=[trace4(gf_mul(e, 1<<j)) for j in range(4)]
        rows.append(row); rhs.append((M>>i)&1)
    A=np.array(rows); b=np.array(rhs)
    # GF(2) 消元
    for col in range(4):
        piv=None
        for r in range(col,4):
            if A[r,col]: piv=r; break
        if piv is None: continue
        A[[col,piv]]=A[[piv,col]]; b[[col,piv]]=b[[piv,col]]
        for r in range(4):
            if r!=col and A[r,col]: A[r]^=A[col]; b[r]^=b[col]
    c=0
    for j in range(4):
        if b[j]: c |= 1<<j
    return c

def phase_direct(errors, M_list):
    """原来的算法：逐位置 popcount"""
    v = 0
    for j, e in enumerate(errors):
        if e: v ^= bin(e & M_list[j]).count('1') & 1
    return v

def phase_trace(errors, M_list):
    """相位-only：累加 e·c_M，最后一次 trace"""
    acc = 0
    for j, e in enumerate(errors):
        if e: acc ^= gf_mul(e, find_c4(M_list[j]))
    return trace4(acc)

if __name__ == '__main__':
    rng = np.random.default_rng(0)
    ok = 0; tot = 200
    for _ in range(tot):
        # 随机错误模式（位置 + 值）
        m = int(rng.integers(1, 4))
        pos = rng.choice(N, size=m, replace=False)
        errors = [0]*N
        for p in pos: errors[p] = int(rng.integers(1, 16))
        M_list = [int(v) for v in rng.integers(0, 16, N)]
        a = phase_direct(errors, M_list)
        b = phase_trace(errors, M_list)
        if a == b: ok += 1
    print(f'两算法一致: {ok}/{tot}')
    print()
    print('省下的电路（每个错误位置）：')
    print('  原来: 12 个 AND (popcount) + XOR 树 ≈ 12 CCX')
    print('  现在: 1 个 GF 乘法 (144 CCX) + 1 次累加')
    print('  ⚠️ 但 GF 乘法比 popcount 贵得多！')
    print()
    print('⇒ 所以「相位-only」省的**不是**电路，而是「不 materialize e_j」')
    print('   即：e_j 从 Forney 直接算进「累加器」，不进单独的 12 位寄存器')
    print('   ⇒ 省的是「35 个 12 位寄存器」= 420 个量子比特（Q -420！）')
