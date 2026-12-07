"""把 R10 基座截断成 R=8：丢掉贡献最小的两组。

贡献度量：|W[r]| 的最大值 × |H2_I[r]| 的最大值。
"""
import sys

import numpy as np

src = sys.argv[1] if len(sys.argv) > 1 else '/tmp/r10/fact/dfthc_r10_b129_c60_brot8.npz'
dst = sys.argv[2] if len(sys.argv) > 2 else '/tmp/r10/fact/dfthc_r8_b129_c60_brot8.npz'
keep = int(sys.argv[3]) if len(sys.argv) > 3 else 8

z = np.load(src, allow_pickle=False)
p = {k: z[k] for k in z.files}
U, W, H2_I = p['U'], p['W'], p['H2_I']
R = U.shape[0]
score = np.abs(W).max(axis=(1, 2)) * np.abs(H2_I).max(axis=1)
order = np.argsort(-score)
kept = sorted(order[:keep].tolist())
print('各组贡献:', np.round(score, 6).tolist())
print('保留 R=%d 组:' % keep, kept)

out = dict(p)
out['U'] = U[kept]
out['W'] = W[kept]
out['H2_I'] = H2_I[kept]
# angle_words = [76 行单体] + [R × B 行 u]（组优先），同步砍
B = U.shape[1]
aw = p['angle_words']
head, body = aw[:76], aw[76:]
assert body.shape[0] == R * B, (body.shape[0], R * B)
body = body.reshape(R, B, -1)
out['angle_words'] = np.concatenate([head, body[kept].reshape(len(kept) * B, -1)], axis=0)
if 'words2' in p:
    w2 = p['words2']
    assert w2.shape[0] == R * B, (w2.shape[0], R * B)
    out['words2'] = w2.reshape(R, B, -1)[kept].reshape(len(kept) * B, -1)
np.savez_compressed(dst, **out)
print('已写', dst, ' U', out['U'].shape, ' W', out['W'].shape)
print('丢弃组的贡献占比 %.2f%%' % (100 * score[[i for i in range(R) if i not in kept]].sum() / score.sum()))
