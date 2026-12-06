"""最小闭环：验证「相位 bit 在「10 位偏移」上的二次拟合」是否成立、是否稀疏。

结构假设（来自 docs/269/270 的 op 级证据）：
  地址 = x >> 10（12 位，4096 段），偏移 = x & 1023（10 位）
  对每个地址段，phase 的每个 bit 是「偏移 10 位」的二次函数（1+10+55=66 项）
"""
import numpy as np, itertools, math
from fractions import Fraction

N = 3133452
PHASE_BITS = 15        # v22 的 15 个相位 wire
ADDR_BITS = 12
OFF_BITS = 10
OFF_MASK = (1 << OFF_BITS) - 1

# 目标相位：frac(1/sqrt(x))，取 41 位定点（v22 用 40-41 位）
PREC = 41

def phase_units(x):
    """返回 frac(1/sqrt(x)) 的 PREC 位定点（整数）。"""
    # 用整数 sqrt 高精度：floor(2^PREC / sqrt(x)) 的小数部分
    # 精确算法：令 s = isqrt(x)，则 1/sqrt(x) 的定点 ≈ 2^PREC // isqrt(x * 2^(2*PREC))
    # 简化：用 Python 大整数
    v = (1 << (2 * PREC)) // x            # (1<<PREC)^2 / x
    r = math.isqrt(v)                      # ≈ 2^PREC / sqrt(x)
    return r & ((1 << PREC) - 1)           # 取小数位（1/sqrt(x) ∈ (0,1]，整数部分最多 1）

def bit_of(val, i):
    return (val >> i) & 1

def fit_quadratic(vals, xs_off):
    """对给定采样，解 GF(2) 二次模型：vals = c0 ^ sum ci*xi ^ sum cij*xi*xj。
    返回 (coeffs, ok)。"""
    terms = [()] + [(i,) for i in range(OFF_BITS)] + \
            [(i, j) for i in range(OFF_BITS) for j in range(i + 1, OFF_BITS)]
    M = []
    b = []
    for off, v in zip(xs_off, vals):
        row = 1  # 常数项
        for t in terms[1:]:
            p = 1
            for i in t:
                p &= (off >> i) & 1
            row = (row << 1) | p
        M.append(row); b.append(v)
    # GF(2) 高斯消元
    piv = {}
    sol = 0
    for row, v in zip(M, b):
        r, val = row, v
        while r:
            p = r.bit_length() - 1
            if p in piv:
                pr, pv = piv[p]
                r ^= pr; val ^= pv
            else:
                piv[p] = (r, val)
                break
        if r == 0 and val == 1:
            return None, False   # 矛盾
    # 回代求一个解
    for p in sorted(piv):
        r, val = piv[p]
        # r 的第 p 位为 1，其余高位已消
        rest = r & ((1 << p) - 1)
        cur = val
        while rest:
            q = rest.bit_length() - 1
            if (sol >> q) & 1:
                cur ^= 1
            rest ^= (1 << q)
        if cur:
            sol |= (1 << p)
    return sol, True

def main():
    # 改成拟合 f_i（41 个 rotation 的控制函数），数据来自 v22 的 bits 矩阵
    z = np.load('/Users/yurentao/Documents/分析/kaggle/QC/experiments/p7_angle/phase_v20.npz')
    B = z['bits']            # (3133452, 45)
    print(f"bits 矩阵 {B.shape}", flush=True)

    # 取一个地址段做检验：段 1000（x ∈ [1024000, 1025024)）
    for addr in (1, 100, 1000, 3000):
        lo = addr << OFF_BITS
        hi = min(lo + (1 << OFF_BITS), N)
        if lo >= N: continue
        sel = np.arange(lo, hi, dtype=np.uint64)
        if len(sel) < (1 << OFF_BITS):
            print(f"\n地址 {addr}: 只有 {len(sel)} 个点（不足 1024），跳过"); continue
        offs = (sel & np.uint64(OFF_MASK)).astype(np.int64)
        print(f"\n=== 地址段 {addr}（x={lo}..{hi-1}，{len(sel)} 点）===", flush=True)
        print(f"{'rotation':>8} {'二次拟合':>8} {'非零项':>7} {'项数/66':>8}", flush=True)
        tot = 0; nok = 0
        for i in range(B.shape[1]):
            vals = [int(B[j, i]) for j in range(lo, hi)]
            sol, ok = fit_quadratic(vals, offs.tolist())
            if not ok:
                print(f"  {i:>6} {'❌':>8}", flush=True); continue
            nok += 1
            nz = bin(sol).count('1') if sol else 0
            tot += nz
            print(f"  {i:>6} {'✅':>8} {nz:>7} {nz/66*100:>7.0f}%", flush=True)
        print(f"  ⇒ 该段：{nok}/{B.shape[1]} 可拟合，总非零项 {tot}", flush=True)

if __name__ == '__main__':
    main()
