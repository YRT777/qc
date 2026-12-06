"""对称 CP 分解（THC）：T[p,q,s,t] ≈ Σ_μν Z_μν (χ_μχ_μᵀ)[p,q] (χ_νχ_νᵀ)[s,t]

算法：Gauss-Seidel ALS
- 把 T 矩阵化为 Tmat (N², N²)
- A[(p,q),μ] = χ_μ[p]χ_μ[q]，则 Tmat ≈ A Z Aᵀ
- 交替：
  (a) 固定 A，解 Z：正规方程 (S⊙S) Z (S⊙S) = Aᵀ Tmat A，S = χχᵀ
  (b) 逐 μ 更新 χ_μ：残差 R = Tmat − Σ_{ν≠μ} Z_μν (χ_νχ_νᵀ 外积项)，
      近似 R ≈ Z_μμ (χ_μχ_μᵀ)⊗(χ_μχ_μᵀ)，取 R 的主奇异向量还原成 χ_μ
"""
import numpy as np


def krao(chi):
    """A[(p,q), μ] = χ_μ[p] χ_μ[q] → (N*N, M)"""
    return np.einsum('mp,mq->pqm', chi, chi).reshape(-1, chi.shape[0])


def solve_Z(A, Tmat, chi):
    """固定 A 解 Z：正规方程 (S⊙S) Z (S⊙S) = Aᵀ Tmat A"""
    S = chi @ chi.T
    B = A.T @ Tmat @ A
    W = S * S
    W = W + 1e-10 * np.trace(W) / max(1, W.shape[0]) * np.eye(W.shape[0])
    # Z = W^{-1} B W^{-1}（对称化）
    Z = np.linalg.solve(W, np.linalg.solve(W, B.T).T)
    return (Z + Z.T) / 2


def update_chi_one(chi, Z, Tmat, mu, N):
    """固定其他列，用残差主奇异向量更新 χ_μ（秩-1 近似）。"""
    M = chi.shape[0]
    A = krao(chi)
    # 残差（去掉 mu 的贡献，含交叉项——用完整 A Z Aᵀ 减 mu 的全部项）
    Zmu = Z[mu].copy()
    # mu 参与的项：Z_mu,nu (χ_μχ_μᵀ)⊗(χ_νχ_νᵀ) 及其转置
    contrib = np.zeros_like(Tmat)
    for nu in range(M):
        if nu == mu:
            continue
        outer = np.outer(A[:, mu], A[:, nu])
        contrib += Z[mu, nu] * (outer + outer.T)
    R = Tmat - contrib
    # 取 R 的主奇异向量，还原成 N×N 的秩-1 矩阵
    u, s, vt = np.linalg.svd(R, full_matrices=False)
    mat = (u[:, 0] * np.sqrt(max(s[0], 0))).reshape(N, N)
    mat = (mat + mat.T) / 2
    # 从秩-1 对称矩阵提取向量（主特征向量）
    ev, evec = np.linalg.eigh(mat)
    v = evec[:, -1] * np.sqrt(max(ev[-1], 0))
    n = np.linalg.norm(v)
    if n < 1e-15:
        return chi
    chi[mu] = v / n
    return chi


def cp_als_sym(T, M, iters=60, seed=0, verbose=True):
    N = T.shape[0]
    Tmat = T.reshape(N * N, N * N)
    tnorm = np.linalg.norm(Tmat)
    rng = np.random.default_rng(seed)
    # 初始化：Tmat 的前 M 个主奇异向量的"秩-1 对称化"
    U, S, Vt = np.linalg.svd(Tmat, full_matrices=False)
    chi = np.zeros((M, N))
    for m in range(M):
        mat = (U[:, m] * np.sqrt(S[m])).reshape(N, N)
        mat = (mat + mat.T) / 2
        ev, evec = np.linalg.eigh(mat)
        v = evec[:, -1] * np.sqrt(max(ev[-1], 0))
        chi[m] = v / max(np.linalg.norm(v), 1e-15)
    errs = []
    for it in range(iters):
        A = krao(chi)
        Z = solve_Z(A, Tmat, chi)
        for mu in range(M):
            chi = update_chi_one(chi, Z, Tmat, mu, N)
        A = krao(chi)
        Z = solve_Z(A, Tmat, chi)
        approx = A @ Z @ A.T
        err = np.linalg.norm(approx - Tmat) / tnorm
        errs.append(float(err))
        if verbose and (it % 10 == 0 or it == iters - 1):
            print(f'  iter {it:3d}  rel_err = {err:.8f}', flush=True)
        if len(errs) > 3 and abs(errs[-2] - errs[-1]) < 1e-10:
            break
    return chi, Z, errs


if __name__ == '__main__':
    N, Mtrue = 6, 4
    rng = np.random.default_rng(0)
    chi_true = rng.standard_normal((Mtrue, N))
    chi_true /= np.linalg.norm(chi_true, axis=1, keepdims=True)
    Zt = rng.standard_normal((Mtrue, Mtrue)); Zt = Zt @ Zt.T
    A = krao(chi_true)
    T = (A @ Zt @ A.T).reshape(N, N, N, N)
    print(f'玩具: N={N}, 真实 M={Mtrue}')
    chi, Z, errs = cp_als_sym(T, Mtrue, iters=300, seed=1)
    print(f'⇒ 最终 rel_err = {errs[-1]:.3e}')
