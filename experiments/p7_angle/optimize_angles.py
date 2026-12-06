"""优化 invsqrt 的 41 个 fine rotation 的舍入，最大化 margin。

原理（来自 collect_phase 的精确相位追踪）：
  每个 Z_POW 的相位贡献 = bits[i]（313 万 x 上的控制向量）× u_i（角度，2^-64 单位）
  err = Σ bits[i]·u_i − target
  worst = max_x |err|/tol(x)
  把某个 u_i 改成 u_i ± 1 ⇒ err 变化 ± bits[i]

  ⇒ 41 个变量、每变量 3 个取值（−1/0/+1）的离散优化，贪心即可。

目标：max 变小 ⇒ min_margin 变大 ⇒ rotation_C 变小 ⇒ cost 降低。
  rotation_C = n_rot·(0.56·log2(1/eps)+5.3)/4，eps = π·margin/2^64/n_rot
  ⇒ margin ×k ⇒ rotation_C 降 0.56·log2(k)/4·n_rot

用法：python3 experiments/p7_angle/optimize_angles.py [--rounds 8]
"""
from __future__ import annotations
import os, json, argparse
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, 'experiments/p7_angle')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rounds', type=int, default=8)
    ap.add_argument('--npz', default=os.path.join(D, 'phase_v20.npz'))
    ap.add_argument('--rots', default=os.path.join(D, 'phase_v20_rots.json'))
    a = ap.parse_args()

    z = np.load(a.npz)
    bits = z['bits'].astype(np.int32)            # (N, 48)
    err = z['err'].astype(np.int64)
    tol = z['tol'].astype(np.int64)
    rots = json.load(open(a.rots, encoding='utf-8'))
    N = err.shape[0]
    print(f"样本 {N:,}   Z_POW {bits.shape[1]} 个   fine {sum(1 for r in rots if r['fine'])} 个")

    tol_f = tol.astype(np.float64)
    def worst(e):
        return float(np.max(np.abs(e) / tol_f))
    def margin(e):
        return int(np.min(tol - np.abs(e)))

    w0 = worst(err); m0 = margin(err)
    print(f"\n初始：worst/tol = {w0:.16f}   min_margin = {m0:,}")

    cur = err.copy()
    delta = np.zeros(bits.shape[1], dtype=np.int64)
    used = set()
    best_w = w0
    for rd in range(a.rounds):
        improved = False
        for i, r in enumerate(rots):
            if not r['fine']:        # Clifford 角不能动（会改层级）
                continue
            base = cur
            best_local = (best_w, 0)
            for d in (-1, 1):
                cand = base + d * bits[:, i].astype(np.int64)
                w = worst(cand)
                if w < best_local[0] - 1e-18:
                    best_local = (w, d)
            if best_local[1] != 0:
                d = best_local[1]
                cur = base + d * bits[:, i].astype(np.int64)
                delta[i] += d
                best_w = best_local[0]
                used.add(i)
                improved = True
        print(f"  第 {rd+1} 轮：worst/tol = {best_w:.16f}  （改了 {len(used)} 个角）")
        if not improved:
            break

    m1 = margin(cur)
    print(f"\n最终：worst/tol = {best_w:.16f}   min_margin = {m1:,}   （×{m1/m0:.3f}）")
    n_rot = sum(1 for r in rots if r['fine'])
    import math
    def rotc(mg):
        eps = math.pi * mg / 2**64 / n_rot
        return n_rot * (0.56 * math.log2(1/eps) + 5.3) / 4
    c0, c1 = rotc(m0), rotc(m1)
    print(f"rotation_C: {c0:.3f} → {c1:.3f}  省 {c0-c1:.3f}")
    print(f"cost 变化: -{(c0-c1)*62:,.0f}  （占 95,345.59 的 {(c0-c1)*62/95345.59*100:.3f}%）")

    out = {'rounds': a.rounds, 'worst0': w0, 'worst1': best_w, 'margin0': m0, 'margin1': m1,
           'delta': {str(i): int(v) for i, v in enumerate(delta) if v != 0},
           'rotc0': c0, 'rotc1': c1}
    json.dump(out, open(os.path.join(D, 'opt_result.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"\n⇒ 改写清单 → experiments/p7_angle/opt_result.json")


if __name__ == '__main__':
    main()
