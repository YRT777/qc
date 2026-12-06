"""Step 4c：经典 BM（带每轮日志），作为电路 BM 的对照基准。

输出每轮的 (L, m, b, Δ, σ 的系数)，供电路逐位对比。

GF(2^12)：POLY12 = 0x10EB
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1')
from gf12_mul import gf12_mul_ref
import random


def gf12_inv(a):
    """暴力求逆（测试用）"""
    if a == 0:
        raise ZeroDivisionError
    for x in range(1, 1 << 12):
        if gf12_mul_ref(a, x) == 1:
            return x
    raise RuntimeError


def bm_classic(syn, trace=False):
    """经典 BM。syn 是 70 个 GF(2^12) 元素。

    返回 (sigma, log)，sigma 是多项式系数（低次在前）。
    """
    n = len(syn)
    L = 0
    m = 1
    b = 1
    C = [1]          # σ
    B = [1]          # 上一个 C
    log = []

    for r in range(n):
        # 1) discrepancy
        d = syn[r]
        for i in range(1, L + 1):
            if i < len(C):
                d ^= gf12_mul_ref(C[i], syn[r - i])

        if trace:
            log.append({
                'round': r, 'L': L, 'm': m, 'b': b, 'delta': d,
                'sigma': C[:], 'B': B[:],
            })

        # 2) 更新
        if d == 0:
            m += 1
        elif 2 * L <= r:
            T = C[:]
            coef = gf12_mul_ref(d, gf12_inv(b))
            need = len(B) + m
            while len(C) < need:
                C.append(0)
            for i in range(len(B)):
                C[i + m] ^= gf12_mul_ref(coef, B[i])
            L = r + 1 - L
            B = T
            b = d
            m = 1
        else:
            coef = gf12_mul_ref(d, gf12_inv(b))
            need = len(B) + m
            while len(C) < need:
                C.append(0)
            for i in range(len(B)):
                C[i + m] ^= gf12_mul_ref(coef, B[i])
            m += 1

        # 记录「更新后」的状态
        if trace:
            log[-1]['sigma_after'] = C[:]
            log[-1]['L_after'] = L
            log[-1]['m_after'] = m
            log[-1]['b_after'] = b

    return C, log


def make_syndrome(err_positions, err_values, n=70):
    """从「错误位置 + 错误值」生成 syndrome：S_j = Σ e_i · α^(j·pos_i)。

    用 α = x（多项式基），所以 α^k 就是 x^k mod f(x)。
    """
    def alpha_pow(k):
        """x^k mod POLY12"""
        from gf12_mul import POLY12
        v = 1
        for _ in range(k):
            v <<= 1
            if v & (1 << 12):
                v ^= POLY12
        return v & 0xFFF

    syn = []
    for j in range(1, n + 1):
        s = 0
        for pos, val in zip(err_positions, err_values):
            s ^= gf12_mul_ref(val, alpha_pow(j * pos))
        syn.append(s)
    return syn


if __name__ == '__main__':
    print('=== 测试 1：小 case（1 个错误，位置 0，值 5）===')
    syn = make_syndrome([0], [5], n=4)
    print(f'  syndrome = {[hex(x) for x in syn]}')
    C, log = bm_classic(syn, trace=True)
    for e in log:
        print(f"  轮{e['round']}: L={e['L']} Δ={e['delta']:#x} σ={[hex(x) for x in e['sigma']]}"
              f" → L'={e['L_after']} σ'={[hex(x) for x in e.get('sigma_after', [])]}")

    print()
    print('=== 测试 2：2 个错误（位置 0 和 1，值 3 和 7）===')
    syn = make_syndrome([0, 1], [3, 7], n=4)
    print(f'  syndrome = {[hex(x) for x in syn]}')
    C, log = bm_classic(syn, trace=True)
    print(f'  最终 σ = {[hex(x) for x in C]}')
    # 验证：σ(α^-pos) 应该 = 0
    from gf12_mul import POLY12
    def alpha_pow(k):
        v = 1
        for _ in range(k):
            v <<= 1
            if v & (1 << 12):
                v ^= POLY12
        return v & 0xFFF
    for pos in (0, 1):
        a = alpha_pow(-pos % 4095)
        val = 0
        for i, c in enumerate(C):
            val ^= gf12_mul_ref(c, alpha_pow((i * (-pos)) % 4095))
        print(f'  σ(α^-{pos}) = {val:#x}（应为 0）')

    print()
    print('=== 测试 3：真实规模（70 个 syndrome，3 个错误）===')
    rnd = random.Random(11)
    err_pos = [rnd.randrange(4095) for _ in range(3)]
    err_val = [rnd.randrange(1, 4096) for _ in range(3)]
    syn = make_syndrome(err_pos, err_val, n=70)
    C, log = bm_classic(syn, trace=True)
    print(f'  错误位置 = {err_pos}')
    print(f'  最终 σ 的度数 = {len(C) - 1}（应为 3）')
    print(f'  轮数 = {len(log)}')
    print(f'  前 5 轮的 Δ：{[hex(e["delta"]) for e in log[:5]]}')
    print(f'  前 5 轮的 L：{[e["L"] for e in log[:5]]}')
    # 保存日志供电路对照
    import json
    out = '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1/bm_reference.json'
    with open(out, 'w') as f:
        json.dump({
            'err_positions': err_pos, 'err_values': err_val,
            'syndrome': syn,
            'final_sigma': C,
            'rounds': [{'r': e['round'], 'L': e['L'], 'm': e['m'], 'b': e['b'],
                        'delta': e['delta'], 'sigma': e['sigma'], 'B': e['B'],
                        'sigma_after': e.get('sigma_after', []),
                        'L_after': e.get('L_after', 0), 'm_after': e.get('m_after', 0), 'b_after': e.get('b_after', 0)} for e in log],
        }, f, indent=1)
    print(f'  ✓ 参考数据已存 {out}')
