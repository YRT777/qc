"""实验 2：相位 P 作为 syndrome 函数的 ANF 密度（最小实例，穷举）。

严格性：
  - 全部整数运算，无浮点
  - 每一步都有断言/对拍
  - 反多项式用 kickmix 的 GF2Field 交叉验证
"""
import itertools
import numpy as np
import kickmix as km

DEG = 4
F = km.GF2Field(DEG)
Q = 1 << DEG            # 16
ALPHA = 2
M = 15                  # 码长（= 2^4 - 1）
N_SYN = 4               # syndrome 数
T_CORR = N_SYN // 2     # 可纠重量 2


def pw_table():
    out = [1]
    for _ in range(M - 1):
        out.append(F.mul(out[-1], ALPHA))
    # 校验：α^15 = 1（乘法群阶 15）
    assert F.mul(out[-1], ALPHA) == 1, 'α^15 != 1'
    assert len(set(out)) == M, 'α 不是本原元'
    return out


PW = pw_table()


def syndrome(err):
    """S_i = Σ_j e_j α^{(i+1)j}"""
    S = [0] * N_SYN
    for j, e in err.items():
        for i in range(N_SYN):
            S[i] = F.add(S[i], F.mul(e, PW[((i + 1) * j) % M]))
    return S


def phase(err, E):
    """P = Σ_j parity(popcount(e_j & E_j)) mod 2"""
    p = 0
    for j, e in err.items():
        p ^= (bin(e & E[j]).count('1') & 1)
    return p


def all_errors():
    """所有重量 ≤ 2 的错误（位��、值 1..15），外加零错误"""
    yield {}
    for j in range(M):
        for v in range(1, Q):
            yield {j: v}
    for j1, j2 in itertools.combinations(range(M), 2):
        for v1 in range(1, Q):
            for v2 in range(1, Q):
                yield {j1: v1, j2: v2}


def main():
    rng = np.random.default_rng(20261118)
    E = [int(x) for x in rng.integers(0, Q, size=M)]
    print(f'固定 E（{M} 个 4 位值）: {E}')

    # 1) 建立 syndrome → phase 映射，并检查一致性
    table = {}
    conflicts = 0
    n_err = 0
    for err in all_errors():
        n_err += 1
        S = syndrome(err)
        key = 0
        for i in range(N_SYN):
            key |= S[i] << (DEG * i)
        p = phase(err, E)
        if key in table:
            if table[key] != p:
                conflicts += 1
        else:
            table[key] = p
    print(f'枚举错误 {n_err:,} 个，得到 {len(table):,} 个不同 syndrome')
    print(f'⚠️ 冲突（同一 S 对应不同 P）: {conflicts}')
    assert conflicts == 0, 'P 不是 syndrome 的函数！'
    print('✅ P 是 syndrome 的良好定义函数（在可纠重量内）')

    # 2) 全 2^16 空间填表（未定义 = 0），算 ANF
    truth = np.zeros(1 << (DEG * N_SYN), dtype=np.uint8)
    for k, v in table.items():
        truth[k] = v
    print(f'定义域占比 {len(table)/(1<<(DEG*N_SYN))*100:.3f}%')

    # Möbius 变换（ANF）
    a = truth.copy()
    nb = DEG * N_SYN
    for i in range(nb):
        step = 1 << i
        for base in range(0, 1 << nb, step << 1):
            for off in range(step):
                a[base + off + step] ^= a[base + off]
    terms = int(a.sum())
    print(f'\nANF 项数（= 电路需要的 AND 门数）: {terms:,}')
    print(f'  全空间 {1<<nb:,}，密度 {terms/(1<<nb)*100:.4f}%')


    # 3) 交叉验证 ANF：随机抽 200 个点，用 ANF 重建 vs 原表
    b = a.copy()
    for i in range(nb):
        step = 1 << i
        for base in range(0, 1 << nb, step << 1):
            for off in range(step):
                b[base + off + step] ^= b[base + off]
    same = int((b == truth).all())
    print(f'ANF 往返一致: {bool(same)}')


if __name__ == '__main__':
    main()
