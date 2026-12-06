"""减少 fine rotation 数：LP 版（对 max|err|/tol 这个目标精确）。

关键观察（2026-11-09）：
  只有 8 个 x 的 |err|/tol > 0.99，2320 个 > 0.8
  ⇒ LP 只需约束「最紧的 top-K 个 x」，变量只有 41 个，规模很小。

LP 形式：
  min t
  s.t.  err_j + B_j·δu ≤ t·tol_j        ∀ j ∈ topK
       −(err_j + B_j·δu) ≤ t·tol_j
  变量 [δu(41), t]

求完舍入到整数（2^-64 单位），再对全部 313 万 x 复核。

用法：python3 experiments/p7_angle/reduce_rots_lp.py --drop 4 --topk 3000
"""
from __future__ import annotations
import os, json, math, argparse
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix, hstack, vstack, eye

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, 'experiments/p7_angle')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--drop', type=int, default=4)
    ap.add_argument('--topk', type=int, default=3000)
    a = ap.parse_args()

    z = np.load(os.path.join(D, 'phase_v20.npz'))
    bits = z['bits'].astype(np.float64)
    err = z['err'].astype(np.float64)
    tol = z['tol'].astype(np.float64)
    rots = json.load(open(os.path.join(D, 'phase_v20_rots.json'), encoding='utf-8'))
    fine = [i for i, r in enumerate(rots) if r['fine']]
    B = bits[:, fine]
    N = len(err)
    print(f"样本 {N:,}   fine {len(fine)}")
    r0 = np.abs(err) / tol
    print(f"基线 worst/tol = {r0.max():.12f}   margin = {int(np.min(tol-np.abs(err))):,}")

    order = np.argsort(-r0)
    top = order[:a.topk]
    print(f"LP 约束：top-{a.topk} 最紧的 x（覆盖 |err|/tol ≥ {r0[top[-1]]:.4f}）")

    U = np.array([float(int(r['units'])) for r in rots if r['fine']], dtype=np.float64)
    ALLC = np.arange(len(fine))

    def solve(cols, tcap=0.985):
        """给定保留列，解 LP，返回 (worst_all, margin_all, du_int)

        ⚠️ 关键：删掉的列贡献是 B_drop·u_drop，删掉后相位少了这部分
           ⇒ 目标误差变成 err_eff = err − B_drop·u_drop
        """
        drop = np.setdiff1d(ALLC, cols)
        e_eff = err.copy()
        if len(drop):
            e_eff = err - B[:, drop] @ U[drop]
        Bs = B[np.ix_(top, cols)]
        e = e_eff[top]; tl = tol[top]
        m = len(cols)
        # 变量 [du(m), t]；目标 min t
        c = np.zeros(m + 1); c[-1] = 1.0
        # 约束1:  Bs du - tl*t <= -e
        A1 = np.hstack([Bs, -tl[:, None]])
        b1 = -e
        # 约束2: -Bs du - tl*t <=  e
        A2 = np.hstack([-Bs, -tl[:, None]])
        b2 = e
        A = np.vstack([A1, A2])
        b = np.concatenate([b1, b2])
        bounds = [(None, None)] * m + [(0, tcap)]
        res = linprog(c, A_ub=A, b_ub=b, bounds=bounds, method='highs')
        if not res.success:
            return None, None, None
        du = res.x[:m]
        du_int = np.round(du)                     # 舍入到整数（2^-64 单位）
        e_all = e_eff + B[:, cols] @ du_int
        w = float(np.max(np.abs(e_all) / tol))
        mg = int(np.min(tol - np.abs(e_all)))
        return w, mg, du_int

    keep = list(range(len(fine)))
    LIMIT = 0.9990     # 留余量：验收门槛（严格 < 1）
    for step in range(a.drop):
        best = None
        for cand in keep:
            cols = [c for c in keep if c != cand]
            w, mg, _ = solve(cols)
            if w is None or w >= LIMIT:
                continue
            if best is None or w < best[0]:
                best = (w, mg, cand)
        if best is None:
            print(f"\n第 {step+1} 次：没有单个删除能让 worst/tol < {LIMIT} —— 停止")
            break
        w, mg, cand = best
        keep.remove(cand)
        print(f"第 {step+1} 次：删 fine#{cand}（Z_POW 列 {fine[cand]}）⇒ worst/tol = {w:.12f}  margin = {mg:,}")

    n0, n1 = len(fine), len(keep)
    if n0 == n1:
        print("\n⇒ 一个都删不掉")
        return
    w1, m1, du = solve(keep)
    def rotc(n, mg):
        eps = math.pi * mg / 2**64 / n
        return n * (0.56 * math.log2(1/eps) + 5.3) / 4
    m0 = int(np.min(tol - np.abs(err)))
    c0, c1 = rotc(n0, m0), rotc(n1, m1)
    cost0 = 95345.59
    d_cost = (c0 - c1) * 62
    print(f"\n结果：fine {n0} → {n1}")
    print(f"  worst/tol = {w1:.12f}   margin = {m1:,}（×{m1/m0:.3f}）")
    print(f"  rotation_C: {c0:.3f} → {c1:.3f}  省 {c0-c1:.3f}")
    print(f"  cost: −{d_cost:,.0f}（占 {d_cost/cost0*100:.3f}%）")
    print(f"  总分：+{25.15083*((1-d_cost/cost0)**(-1/3)-1):.4f}")
    json.dump({'dropped': [fine[c] for c in range(len(fine)) if c not in keep],
               'keep': [fine[c] for c in keep], 'worst': w1, 'margin': m1,
               'rotc0': c0, 'rotc1': c1,
               'du_int': {str(fine[c]): int(du[k]) for k, c in enumerate(keep)}},
              open(os.path.join(D, 'reduce_lp.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"\n⇒ experiments/p7_angle/reduce_lp.json")


if __name__ == '__main__':
    main()
