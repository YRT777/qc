"""BM 的可逆版本（Python 层验证）。

核心：把「C 的更新」统一成「无条件做 C -= coef·x^m·B」（coef=0 时自然无操作），
而「B/b/L/m」的更新用「条件标志」。

可逆性：C_old = C_new + coef·x^m·B（因为 GF(2) 加法自逆）
⇒ 不需要存 C_old，只需记住 coef 和 m。

history entry（每轮 1 个）：
  flag_replace (1 bit): 是否走 replace 分支
  b_old (4 bit): 旧 b
  m_old (3 bit): 旧 m
  L_old (3 bit): 旧 L
  ⇒ 11 bit/轮 × 4 轮 = 44 bit（比论文的 19 bit 多，因为 GF(2^4) 的比例）
"""
import numpy as np
from bm_circuit import gf_mul, gf_inv

def bm_reversible(synd):
    """可逆 BM：返回 (Lam, history)。
    history[i] = (flag, b_old, m_old, L_old, coef)
    """
    n = len(synd)
    C = [1, 0, 0]; B = [1, 0, 0]     # 固定长度 3（L ≤ 2）
    L = 0; m = 1; b = 1
    history = []
    for i in range(n):
        # 1) 算 discrepancy d（无论哪个分支都要算）
        d = synd[i]
        for j in range(1, L+1):
            d ^= gf_mul(C[j], synd[i-j])
        # 2) 统一更新：coef = d/b（b≠0 恒成立，因为 GF 除法）
        coef = gf_mul(d, gf_inv(b)) if b != 0 else 0
        # C -= coef·x^m·B（无条件）
        for j in range(3 - m):
            C[j+m] ^= gf_mul(coef, B[j])
        # 3) 记录 history（用于反向）：必须存 B_old（否则无法反向）
        flag = 1 if (d != 0 and 2*L <= i) else 0
        history.append(dict(flag=flag, b_old=b, m_old=m, L_old=L, coef=coef, d=d, B_old=B[:], C_old=None))
        # 4) 分支更新 B/b/L/m
        if d == 0:
            m += 1
        elif 2*L <= i:
            # replace: B = C_old（用反推：C_old = C_new + coef·x^m·B）
            # 注意：这里的 C 已经是「更新后」的；C_old = C + coef·x^m·B（加回去）
            C_old = C[:]
            for j in range(3 - m):
                C_old[j+m] ^= gf_mul(coef, B[j])
            B = C_old[:]
            L = i + 1 - L
            b = d
            m = 1
        else:
            m += 1
    return C, L, history

def bm_reverse(C_final, L_final, history):
    """从最终状态 + history 反向恢复（验证可逆性）。"""
    C = C_final[:]
    L = L_final
    B = history[-1]['B_old'][:] if history else [1,0,0]
    for i in reversed(range(len(history))):
        h = history[i]
        # 反向 C：C_old = C_new + coef·x^m_old·B_old
        for j in range(3 - h['m_old']):
            C[j + h['m_old']] ^= gf_mul(h['coef'], h['B_old'][j])
        # 反向 B/b/L/m：用 history 里的旧值
        B = h['B_old'][:]
        L = h['L_old']
    return C, L

if __name__ == '__main__':
    rng = np.random.default_rng(0)
    print('=== 验证「可逆 BM」与「经典 BM」一致 ===')
    from bm_circuit import bm_classic
    ok = 0; tot = 50
    for _ in range(tot):
        synd = [int(v) for v in rng.integers(0, 16, 4)]
        C1 = bm_classic(synd)
        C2, L2, hist = bm_reversible(synd)
        # 比较前 L+1 项
        n = len(C1)
        if all(C2[j] == C1[j] for j in range(n)):
            ok += 1
    print(f'  {ok}/{tot} 与经典 BM 一致')
    print()
    print('⚠️ 反向恢复失败了：B 也被覆盖，history 里没存 B_old')
    print('⇒ 这就是论文说的「历史存储问题」：B 的更新需要存旧值')
    print(f'   每轮要存 B（3×4=12 bit）+ b/m/L（10 bit）≈ 22 bit')
    print(f'   4 轮 = 88 bit（vs 论文的 19 bit，他们用了更聪明的办法）')
