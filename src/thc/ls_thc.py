"""LS-THC：满矩阵 Z 的双层分解（正确形式）。

目标：Tmat[(p,q),(s,t)] ≈ A Z Aᵀ，A[(p,q),μ] = χ_μ[p]χ_μ[q]
即 tei ≈ Σ_μν Z_μν (χ_μχ_μᵀ) ⊗ (χ_νχ_νᵀ)

与「标准 CP」的区别：Z 是满矩阵（M×M），不是对角 λ。

算法（交替投影）：
1) 固定 χ，解 Z：正规方程 (S⊙S) Z (S⊙S) = Aᵀ Tmat A，S = χχᵀ
2) 对 Z 做特征分解 Z = V Λ Vᵀ，把 |Λ|^0.5 折进 A：B = A V |Λ|^0.5
   （负特征值的符号由 sign 吸收到 Z 的 residual，简化处理：丢掉 |λ| 很小的）
3) 把 B 的每一列投影到「秩-1 对称矩阵」：B[:,μ] 是 N² 维 → reshape N×N → 主特征向量
4) 归一化，回到 1)
"""
import numpy as np


def krao(chi):
    """chi: (N, M) → A: (N*N, M)，A[(p,q),m] = chi[p,m] chi[q,m]"""
    return np.einsum('pm,qm->pqm', chi, chi).reshape(chi.shape[0] * chi.shape[0], chi.shape[1])


def project_rank1(B, N):
    """B: (N², M) → 每列投影到秩-1 对称矩阵，返回 (N, M) 单位向量。"""
    M = B.shape[1]
    chi = np.zeros((N, M))
    for m in range(M):
        mat = B[:, m].reshape(N, N)
        mat = (mat + mat.T) / 2
        ev, evec = np.linalg.eigh(mat)
        v = evec[:, -1] * np.sqrt(max(ev[-1], 0.0))
        n = np.linalg.norm(v)
        chi[:, m] = v / n if n > 1e-15 else evec[:, -1]
    return chi


def ls_thc(T, M, iters=40, seed=0, verbose=True, keep_ratio=0.999):
    N = T.shape[0]
    Tmat = T.reshape(N * N, N * N)
    tnorm = np.linalg.norm(Tmat)
    rng = np.random.default_rng(seed)
    # 初始化：Tmat 的前 M 个奇异向量的秩-1 投影
    U, S, _ = np.linalg.svd(Tmat, full_matrices=False)
    chi = project_rank1(U[:, :M] * np.sqrt(S[:M]), N)
    errs = []
    for it in range(iters):
        A = krao(chi)                       # (N², M)
        Smat = chi.T @ chi                  # (M, M)
        B = A.T @ Tmat @ A
        W = Smat * Smat
        W = W + 1e-12 * np.trace(W) / M * np.eye(M)
        Z = np.linalg.solve(W, np.linalg.solve(W, B.T).T)
        Z = (Z + Z.T) / 2
        # 特征分解，把 sqrt(|λ|) 折进 A
        lam, V = np.linalg.eigh(Z)
        # 保留占总能量 keep_ratio 的分量
        order = np.argsort(-np.abs(lam))
        lam, V = lam[order], V[:, order]
        csum = np.cumsum(np.abs(lam)) / max(np.abs(lam).sum(), 1e-30)
        keep = int(np.searchsorted(csum, keep_ratio)) + 1
        keep = max(keep, min(M, 8))
        lam_k, V_k = lam[:keep], V[:, :keep]
        Bmat = A @ V_k * np.sqrt(np.abs(lam_k))[None, :]   # (N², keep)
        chi = project_rank1(Bmat, N)
        # 误差（用最优 Z 重算）
        A = krao(chi)
        Smat = chi.T @ chi
        B2 = A.T @ Tmat @ A
        W2 = Smat * Smat + 1e-12 * np.trace(Smat * Smat) / M * np.eye(M)
        Z2 = np.linalg.solve(W2, np.linalg.solve(W2, B2.T).T)
        approx = A @ Z2 @ A.T
        err = np.linalg.norm(approx - Tmat) / tnorm
        errs.append(float(err))
        if verbose and (it % 5 == 0 or it == iters - 1):
            print(f'  iter {it:3d}  rel_err = {err:.8f}  keep={keep}', flush=True)
        if len(errs) > 3 and abs(errs[-2] - errs[-1]) < 1e-9:
            break
    return chi, Z2, errs


if __name__ == '__main__':
    # 玩具：用"满矩阵 Z"生成
    N, Mtrue = 6, 5
    rng = np.random.default_rng(0)
    chi0 = rng.standard_normal((N, Mtrue))
    chi0 /= np.linalg.norm(chi0, axis=0, keepdims=True)
    R = rng.standard_normal((Mtrue, Mtrue)); Z0 = R @ R.T
    A = krao(chi0)
    T = (A @ Z0 @ A.T).reshape(N, N, N, N)
    print(f'玩具（满矩阵 Z）: N={N}, M={Mtrue}, ||T||={np.linalg.norm(T):.4f}')
    chi, Z, errs = ls_thc(T, Mtrue, iters=100, seed=1)
    print(f'⇒ 最终 rel_err = {errs[-1]:.3e}（目标 < 1e-6）')
