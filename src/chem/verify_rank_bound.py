"""重建 (85,15,28) 张量并求展平秩，验 547 的「秩=85」。
term: target_direction(28 位) + factors [[h1,l1],[h2,l2]]
kern = h1⊗l1 ⊕ h2⊗l2
"""
import json
import sys

import numpy as np

H, L, J = 85, 15, 28


def mask_bits(m, n):
    return np.array([(m >> i) & 1 for i in range(n)], dtype=np.uint8)


def build(plans):
    T = np.zeros((H, L, J), dtype=np.uint8)
    nterm = 0
    for path in plans:
        plan = json.load(open(path))
        for stage in plan['stage_terms']:
            for t in stage:
                (h1, l1), (h2, l2) = t['factors'][0], t['factors'][1]
                kern = np.outer(mask_bits(h1, H), mask_bits(l1, L)) ^ np.outer(mask_bits(h2, H), mask_bits(l2, L))
                dj = mask_bits(t['target_direction'], J).astype(np.uint8)
                T ^= kern[:, :, None] * dj[None, None, :]
                nterm += 1
    return T, nterm


def gf2_rank(M):
    M = M.copy() % 2
    rows, cols = M.shape
    r = 0
    for c in range(cols):
        nz = np.nonzero(M[r:, c])[0]
        if nz.size == 0:
            continue
        p = r + nz[0]
        M[[r, p]] = M[[p, r]]
        cols_nz = np.nonzero(M[r])[0]
        for i in np.nonzero(M[:, c])[0]:
            if i != r:
                M[i, cols_nz] ^= 1
        r += 1
        if r == rows:
            break
    return r


if __name__ == '__main__':
    plans = sys.argv[1:]
    T, n = build(plans)
    flat = T.reshape(H, L * J)
    print('项数 %d（每 term = 1 乘积）' % n)
    print('张量非零元 %d / %d' % (int(T.sum()), T.size))
    print('展平 (85, 420) 的 GF(2) 秩 =', gf2_rank(flat))
    print('⇒ rank-1 项下界 = 秩；乘积下界 = ceil(秩/2) = %d' % ((gf2_rank(flat) + 1) // 2))
