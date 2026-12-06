"""优化的可逆 BM：不存 B_old，用「C_new 反推 C_old」的公式。

关键：
  C_new = C_old + coef·x^m·B_old
  ⇒ C_old = C_new + coef·x^m·B_old     （GF(2) 加法自逆）
  ⇒ 需要 B_old？是的，B_old 出现在公式里！

但如果「只在 replace 分支才需要 B」，而 replace 分支的 B_old 就是「上一次 replace 时的 C」——
⇒ 可以「用一个指针/索引」记「B 指向哪个历史 C」？那还是要存。

更好的办法（论文的）：让 B 的更新也「无历史」：
  replace 时 B ← C_old。而 C_old = C_new + coef·x^m·B。
  如果「先把 B 存到临时（B_tmp），再更新 C，再 B ← C_old」——
  B_tmp 就是「旧 B」，必须存（因为下一步还要用它算新的 B）。

⇒ 结论：B_old 无法避免（除非改变算法结构）。
   论文的「19 bit」可能是「只存 1 个 entry」而非「每轮」——因为大多数轮不 replace。
"""
import numpy as np
from bm_circuit import gf_mul, gf_inv

def bm_opt(synd):
    """返回 (C, L, entries)，entries 只在 replace 分支记录。"""
    n = len(synd)
    C = [1,0,0]; B = [1,0,0]
    L = 0; m = 1; b = 1
    entries = []
    for i in range(n):
        d = synd[i]
        for j in range(1, L+1): d ^= gf_mul(C[j], synd[i-j])
        coef = gf_mul(d, gf_inv(b)) if b else 0
        for j in range(3 - m): C[j+m] ^= gf_mul(coef, B[j])
        if d == 0:
            m += 1
        elif 2*L <= i:
            # replace：记 entry（b_old, m_old, L_old, coef, B_old）
            entries.append(dict(i=i, b=b, m=m, L=L, coef=coef, B=B[:]))
            C_old = C[:]
            for j in range(3 - m): C_old[j+m] ^= gf_mul(coef, B[j])
            B = C_old[:]
            L = i+1-L; b = d; m = 1
        else:
            m += 1
    return C, L, entries

if __name__ == '__main__':
    rng = np.random.default_rng(0)
    # 统计：4 轮里多少次 replace
    cnts = []
    for _ in range(500):
        synd = [int(v) for v in rng.integers(0, 16, 4)]
        C, L, ent = bm_opt(synd)
        cnts.append(len(ent))
    import collections
    print('4 轮 BM 里 replace 次数分布:')
    for k, v in sorted(collections.Counter(cnts).items()):
        print(f'  {k} 次: {v}/500')
    print()
    print('⇒ 若大多数情况的 replace ≤1 次，那「1 个 entry」就够（与论文一致）')
    print(f'   平均 replace 次数 = {np.mean(cnts):.2f}')
