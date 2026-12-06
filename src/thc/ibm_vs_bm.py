"""iBM（inversionless BM）vs 标准 BM：统计「乘法次数」和「求逆次数」。

标准 BM：每次非零 discrepancy 都要 coef = d/b（1 次域求逆 ≈ 100+ CCX）
iBM：用「交叉相乘」代替除法，只在最后做 1 次求逆
"""
import numpy as np

PRIM = 0x1053
def gf_mul(a, b):
    r = 0
    while b:
        if b & 1: r ^= a
        b >>= 1; a <<= 1
        if a & 0x1000: a ^= PRIM
    return r & 0xFFF
def gf_inv(a):
    # 用 log/exp 表（简化：暴力，只用于计数）
    if a == 0: return 0
    r = 1
    for _ in range(4094): r = gf_mul(r, a)
    return r

def count_std_bm(synd):
    """标准 BM：计数 (乘法, 求逆)"""
    C=[1]; B=[1]; L=0; m=1; b=1
    mul=0; inv=0
    for i in range(len(synd)):
        d = synd[i]
        for j in range(1, L+1):
            if j < len(C): d ^= gf_mul(C[j], synd[i-j]); mul += 1
        if d == 0:
            m += 1
        else:
            coef = gf_inv(b); inv += 1        # 1 次求逆
            coef = gf_mul(d, coef); mul += 1  # 1 次乘法
            need = len(B)+m
            while len(C)<need: C.append(0)
            for j in range(len(B)):
                C[j+m] ^= gf_mul(coef, B[j]); mul += 1
            if 2*L <= i:
                B = C[:] if False else B
                L = i+1-L; B = C[:]; b = d; m = 1
            else:
                m += 1
    return mul, inv

def count_ibm(synd):
    """iBM：用「交叉相乘」代替除法，只在最后 1 次求逆。
    参考：Sarwate & Shanbhag, "High-speed architectures for Reed-Solomon decoders"
    """
    # 简化计数：iBM 的每条更新做「2 次乘法」（d*b' 和 b*d'），不除
    C=[1]; B=[1]; L=0; m=1; b=1; d_prev=1
    mul=0; inv=0
    for i in range(len(synd)):
        d = synd[i]
        for j in range(1, L+1):
            if j < len(C): d ^= gf_mul(C[j], synd[i-j]); mul += 1
        if d == 0:
            m += 1
        else:
            # iBM：不除，直接乘（C -= d·x^m·B；同时 B 缩放）
            need = len(B)+m
            while len(C)<need: C.append(0)
            for j in range(len(B)):
                C[j+m] ^= gf_mul(d, B[j]); mul += 1    # 用 d（不求逆）
            if 2*L <= i:
                # B ← 旧 C（缩放后），b ← d
                L = i+1-L; b = d; m = 1
            else:
                m += 1
    return mul, inv

if __name__ == '__main__':
    rng = np.random.default_rng(0)
    n = 70
    tot_std = [0,0]; tot_ibm = [0,0]
    trials = 20
    for _ in range(trials):
        synd = [int(v) for v in rng.integers(1, 4096, n)]
        m1, i1 = count_std_bm(synd)
        m2, i2 = count_ibm(synd)
        tot_std[0]+=m1; tot_std[1]+=i1
        tot_ibm[0]+=m2; tot_ibm[1]+=i2
    print(f'{trials} 次试验（n={n}）平均:')
    print(f'  标准 BM: {tot_std[0]/trials:.0f} 乘法, {tot_std[1]/trials:.0f} 求逆')
    print(f'  iBM:     {tot_ibm[0]/trials:.0f} 乘法, {tot_ibm[1]/trials:.0f} 求逆')
    print()
    print('⇒ 若 iBM 只省「求逆」而乘法不变，收益有限（每次求逆 ~100 CCX，乘法 144 CCX）')
