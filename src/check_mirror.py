"""镜像测试：BM 生成器里 euclid 与 euclid_inv 是否互为精确逆序。

做法：拦 set_phase 记录每次相位切换时的 tape 长度，切出两段的算子序列，
把 euclid_inv 反转后与 euclid 逐条比对（比较 op 码与全部线号）。
"""
import sys

BASE = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo'
sys.path.insert(0, BASE)
sys.path.insert(0, BASE + '/tasks/dqi-reed-solomon/circuits/discovered')

import circuit as C

MARKS = []
_orig = None


def main():
    import uncompute.builder as B

    _orig = B.Builder.set_phase

    def patched(self, name):
        MARKS.append((name, len(self._items)))
        return _orig(self, name)

    B.Builder.set_phase = patched
    b = C.build()[0]

    # 按相位名顺序切：euclid* 在 sweep 之前，euclid_inv* 在 omega_restore 之前
    def first_pos(prefix):
        for name, pos in MARKS:
            if name and name.startswith(prefix):
                return pos
        return None

    p_e = first_pos('euclid/setup')
    p_s = first_pos('sweep')
    p_ei = first_pos('euclid_inv/setup')
    p_or = first_pos('omega_restore/m00')
    print('边界: euclid %s  sweep %s  euclid_inv %s  omega_restore %s' % (p_e, p_s, p_ei, p_or))
    spans = {'euclid': [(p_e, p_s)], 'euclid_inv': [(p_ei, p_or)]}
    (a0, a1), = spans['euclid'][:1]
    (b0, b1), = spans['euclid_inv'][:1]
    A = list(b._items[a0:a1])
    Bn = list(b._items[b0:b1])
    print('euclid 段 %d 个 op，euclid_inv 段 %d 个 op' % (len(A), len(Bn)))
    if len(A) != len(Bn):
        print('长度不等 ⇒ 不是严格镜像')
    import collections
    ca = collections.Counter(x[0] for x in A)
    cb = collections.Counter(x[0] for x in Bn)
    print('euclid 算子构成:', dict(ca.most_common(6)))
    print('euclid_inv 构成 :', dict(cb.most_common(6)))
    rev = list(reversed(Bn))
    same = sum(1 for x, y in zip(A, rev) if x == y)
    print('逐条逆序相等 %d / %d（%.3f%%）' % (same, min(len(A), len(rev)), 100.0 * same / max(min(len(A), len(rev)), 1)))


if __name__ == '__main__':
    main()
