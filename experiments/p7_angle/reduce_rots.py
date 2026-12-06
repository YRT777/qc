"""减少 invsqrt 的 fine rotation 数：贪心删除 + 加权最小二乘重拟合。

原理：
  target ≈ Σ_i bits[i] · u[i]（41 个 fine rotation）
  删掉一些 i ⇒ 只剩子集 B，求 u 使 ||(B·u − target)/tol|| 最小
  ⇒ 用「1/tol 加权」的最小二乘（逼近 max|err|/tol 这个目标）
  然后算 worst/tol 和 min_margin；PASS 才算数。

收益换算：
  rotation_C = n_rot·(0.56·log2(1/eps)+5.3)/4,  eps = π·margin/2^64/n_rot
  删 1 个 ≈ 省 7.5；删 4 个 ≈ 省 23~30 ⇒ cost −1.5~1.9%

用法：python3 experiments/p7_angle/reduce_rots.py [--drop 4] [--iters 400]
"""
from __future__ import annotations
import os, json, math, argparse
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, 'experiments/p7_angle')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--drop', type=int, default=4)
    ap.add_argument('--iters', type=int, default=300, help='IRLS 迭代次数')
    a = ap.parse_args()

    z = np.load(os.path.join(D, 'phase_v20.npz'))
    bits = z['bits'].astype(np.float64)
    err = z['err'].astype(np.float64)
    tol = z['tol'].astype(np.float64)
    rots = json.load(open(os.path.join(D, 'phase_v20_rots.json'), encoding='utf-8'))
    fine = [i for i, r in enumerate(rots) if r['fine']]
    print(f"样本 {len(err):,}   Z_POW {bits.shape[1]}   fine {len(fine)}")
    print(f"基线：worst/tol = {np.max(np.abs(err)/tol):.12f}   margin = {int(np.min(tol-np.abs(err))):,}")

    B = bits[:, fine]                       # (N, 41)
    err0 = err.copy()

    def fit(cols):
        """给定保留的列索引（相对 B），做加权最小二乘求 δu，返回 (worst, margin, du)"""
        Bs = B[:, cols]
        w = 1.0 / tol
        # 初始：普通加权最小二乘
        A = Bs * w[:, None]
        b = -(err0) * w
        du, *_ = np.linalg.lstsq(A, b, rcond=None)
        for _ in range(a.iters):
            e = (err0 + Bs @ du) * w
            # IRLS：给大残差更大权重（逼近 L∞）
            ww = w * (np.abs(e) ** 0.5 + 1e-30)
            A = Bs * ww[:, None]
            b = -err0 * ww
            du_new, *_ = np.linalg.lstsq(A, b, rcond=None)
            if np.max(np.abs((err0 + Bs @ du_new) * w)) >= np.max(np.abs((err0 + Bs @ du) * w)) - 1e-15:
                du = du_new
                break
            du = du_new
        e = err0 + Bs @ du
        return float(np.max(np.abs(e) / tol)), int(np.min(tol - np.abs(e))), du

    keep = list(range(len(fine)))
    hist = []
    for step in range(a.drop):
        best = None
        for cand in keep:
            cols = [c for c in keep if c != cand]
            w_, m_, _ = fit(cols)
            if w_ < 0.9999 and (best is None or w_ < best[0]):
                best = (w_, m_, cand)
        if best is None:
            print(f"\n第 {step+1} 次：没有任何单个删除能保持 worst/tol < 0.9999 —— 停止")
            break
        w_, m_, cand = best
        keep.remove(cand)
        hist.append((fine[cand], w_, m_))
        print(f"第 {step+1} 次：删 fine#{cand}（全局 Z_POW 列 {fine[cand]}）⇒ worst/tol = {w_:.12f}  margin = {m_:,}")

    n0, n1 = len(fine), len(keep)
    if n0 == n1:
        print("\n⇒ 一个都删不掉（每个删除都会让 worst/tol 越过 1）")
        return
    w1, m1, du = fit(keep)

    def rotc(n, mg):
        eps = math.pi * mg / 2**64 / n
        return n * (0.56 * math.log2(1/eps) + 5.3) / 4
    m0 = int(np.min(tol - np.abs(err0)))
    c0, c1 = rotc(n0, m0), rotc(n1, m1)
    print(f"\n结果：fine rotation {n0} → {n1}")
    print(f"  worst/tol = {w1:.12f}   margin = {m1:,}（原 {m0:,}，×{m1/m0:.3f}）")
    print(f"  rotation_C: {c0:.3f} → {c1:.3f}  省 {c0-c1:.3f}")
    print(f"  cost: −{(c0-c1)*62:,.0f}  （占 95,345.59 的 {(c0-c1)*62/95345.59*100:.3f}%）")
    print(f"  总分：+{25.15083*((1-(c0-c1)*62/95345.59)**(-1/3)-1):.4f}")
    out = {'dropped_cols': [fine[c] for c in range(len(fine)) if c not in keep],
           'keep_cols': [fine[c] for c in keep], 'worst': w1, 'margin': m1,
           'rotc0': c0, 'rotc1': c1, 'du': [float(x) for x in du]}
    json.dump(out, open(os.path.join(D, 'reduce_result.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"\n⇒ experiments/p7_angle/reduce_result.json")


if __name__ == '__main__':
    main()
