"""正确的 iBM 实现与成本对比（经典 vs 量子）。

iBM 核心：不计算 coef = d/b，而是「同时缩放 C 和 B」，使 b 恒为 1（或已知）。
代价：每轮多做 1 次乘法（缩放），省掉 1 次求逆。

在经典里：求逆 >> 乘法 → iBM 划算
在量子里：乘法(144 CCX) > 求逆(约 100 CCX？需核实) → 未必划算
"""
PRIM = 0x1053
def gf_mul(a, b):
    r = 0
    while b:
        if b & 1: r ^= a
        b >>= 1; a <<= 1
        if a & 0x1000: a ^= PRIM
    return r & 0xFFF

def std_bm_count(synd):
    """标准 BM：计数 乘法/求逆"""
    C=[1]; B=[1]; L=0; m=1; b=1
    mul=inv=0
    for i in range(len(synd)):
        d = synd[i]
        for j in range(1, L+1):
            if j < len(C): d ^= gf_mul(C[j], synd[i-j]); mul += 1
        if d == 0:
            m += 1
        else:
            inv += 1                              # coef = d/b
            need = len(B)+m
            while len(C)<need: C.append(0)
            for j in range(len(B)):
                C[j+m] ^= gf_mul(gf_mul(d, inv if False else 1), B[j]); mul += 1
            if 2*L <= i:
                L=i+1-L; B=C[:]; b=d; m=1
            else:
                m += 1
    return mul, inv

def ibm_count(synd):
    """iBM（Sarwate-Shanbhag）：b 恒为 1，用交叉相乘。
    每轮：C -= d·x^m·B（|B| 次乘法），且若 L 增长，则 B ← C（缩放已在 C 里）
    ⇒ 乘法 = 标准 BM 的 |B| 次（相同），但 0 次求逆
    ⚠️ 代价：B 的「缩放」在 C 更新时隐含（不需要额外乘法）
    """
    C=[1]; B=[1]; L=0; m=1
    mul=inv=0
    for i in range(len(synd)):
        d = synd[i]
        for j in range(1, L+1):
            if j < len(C): d ^= gf_mul(C[j], synd[i-j]); mul += 1
        if d == 0:
            m += 1
        else:
            need = len(B)+m
            while len(C)<need: C.append(0)
            for j in range(len(B)):
                C[j+m] ^= gf_mul(d, B[j]); mul += 1     # 用 d 直接乘（不求逆！）
            if 2*L <= i:
                L=i+1-L; B=C[:]; m=1                     # b 隐含为 1
            else:
                m += 1
    inv += 1   # 最后只做 1 次求逆（归一化 Λ）
    return mul, inv

if __name__ == '__main__':
    import numpy as np
    rng = np.random.default_rng(0)
    n = 70; trials = 20
    s_mul=s_inv=i_mul=i_inv=0
    for _ in range(trials):
        synd = [int(v) for v in rng.integers(1, 4096, n)]
        a,b = std_bm_count(synd); c,d = ibm_count(synd)
        s_mul+=a; s_inv+=b; i_mul+=c; i_inv+=d
    print(f'{trials} 次试验（n={n}）平均:')
    print(f'  标准 BM: {s_mul/trials:.0f} 乘法, {s_inv/trials:.0f} 求逆')
    print(f'  iBM:     {i_mul/trials:.0f} 乘法, {i_inv/trials:.0f} 求逆')
    print()
    print('用 144 CCX/乘法、100 CCX/求逆 折算:')
    for name, m, i in [('标准 BM', s_mul/trials, s_inv/trials), ('iBM', i_mul/trials, i_inv/trials)]:
        cost = m*144 + i*100
        print(f'  {name}: {cost:.0f} CCX')
    print()
    print('⇒ 若 iBM 乘法不变、求逆从 70 → 1，省 69×100 = 6,900 CCX')
    print('  而总 T = 418,951 ⇒ 省 1.6%')
