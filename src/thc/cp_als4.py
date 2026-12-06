"""4-way 对称 CP-ALS（正确的版本）。

目标：T[p,q,s,t] ≈ Σ_μ a_μ[p] a_μ[q] a_μ[s] a_μ[t] * λ_μ
对称 CP：4 个 mode 共用同一矩阵 A (N, M)。

标准 ALS（mode-1 更新）：
  A ← T_(1) · (A ⊙ A ⊙ A) · (AᵀA ⊙ AᵀA ⊙ AᵀA)^{-1}
其中 T_(1) 是 mode-1 展开（N, N³）。

对称化：每次更新后，4 个 mode 平均（这里直接用同一 A 重算）。
"""
import numpy as np


def unfolding_mode1(T, N):
    """T: (N,N,N,N) → (N, N^3)，mode-1 展开（p 为行，其余为列）。"""
    return np.ascontiguousarray(T.reshape(N, N * N * N))


def mtkrprod(A, Tmat1, N):
    """T_(1) · (A ⊙ A ⊙ A)，用 einsum 分步算，避免构造 N³×M 大矩阵。

    result[p, μ] = Σ_{q,s,t} T[p,q,s,t] · A[q,μ] A[s,μ] A[t,μ]
    """
    M = A.shape[1]
    # 先收缩 t：Y1[p,q,s,μ] = Σ_t T[p,q,s,t] A[t,μ]
    Y1 = np.einsum('pqst,tm->pqsm', Tmat1.reshape(-1, N, N, N), A, optimize=True)
    # 再收缩 s
    Y2 = np.einsum('pqsm,sm->pqm', Y1, A, optimize=True)
    # 再收缩 q
    Y3 = np.einsum('pqm,qm->pm', Y2, A, optimize=True)
    return Y3


def cp_als_sym(T, M, iters=50, seed=0, verbose=True):
    N = T.shape[0]
    tnorm = np.linalg.norm(T)
    rng = np.random.default_rng(seed)
    # 初始化：T 的对角 a_μ ∝ 主特征向量（用 Tmat 的 SVD 前 M 个）
    Tmat = T.reshape(N * N, N * N)
    U, S, _ = np.linalg.svd(Tmat, full_matrices=False)
    A = np.zeros((N, M))
    for m in range(M):
        mat = (U[:, m] * np.sqrt(S[m])).reshape(N, N)
        mat = (mat + mat.T) / 2
        ev, evec = np.linalg.eigh(mat)
        A[:, m] = evec[:, -1]
    A /= np.maximum(np.linalg.norm(A, axis=0, keepdims=True), 1e-15)

    Tmat1 = unfolding_mode1(T, N)
    errs = []
    for it in range(iters):
        # ---- 更新 A：T 对称，只算 mode-0（因为 4 个 mode 的展开在对称张量上等价） ----
        num = mtkrprod(A, Tmat1, N)                   # (N, M)
        G = A.T @ A                                   # (M, M)
        Ginv = np.linalg.pinv(G * G * G)              # (M, M)
        A = num @ Ginv
        A /= np.maximum(np.linalg.norm(A, axis=0, keepdims=True), 1e-15)
        # ---- 用 A 做最小二乘求 λ：解 (G^4) λ = b（G[μν] = a_μ·a_ν） ----
        G = A.T @ A
        G4 = G ** 4
        b = np.einsum('pqst,pm,qm,sm,tm->m', T, A, A, A, A, optimize=True)
        try:
            lam = np.linalg.solve(G4, b)
        except np.linalg.LinAlgError:
            lam = np.linalg.lstsq(G4, b, rcond=None)[0]
        approx = np.einsum('pm,qm,sm,tm,m->pqst', A, A, A, A, lam, optimize=True)
        err = np.linalg.norm(approx - T) / tnorm
        errs.append(float(err))
        if verbose and (it % 5 == 0 or it == iters - 1):
            print(f'  iter {it:3d}  rel_err = {err:.8f}', flush=True)
        if len(errs) > 3 and abs(errs[-2] - errs[-1]) < 1e-10:
            break
    return A, lam, errs


if __name__ == '__main__':
    N, Mtrue = 6, 4
    rng = np.random.default_rng(0)
    A0 = rng.standard_normal((N, Mtrue))
    A0 /= np.linalg.norm(A0, axis=0, keepdims=True)
    lam0 = rng.uniform(1, 3, Mtrue)
    T = np.einsum('pm,qm,sm,tm,m->pqst', A0, A0, A0, A0, lam0, optimize=True)
    print(f'玩具: N={N}, M={Mtrue}, ||T||={np.linalg.norm(T):.4f}')
    A, lam, errs = cp_als_sym(T, Mtrue, iters=100, seed=1)
    print(f'⇒ 最终 rel_err = {errs[-1]:.3e}（目标 < 1e-6）')
