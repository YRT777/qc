"""8 个独立 rank 的 Gauss-Seidel 分解（拟合 tei）。

结构：tei ≈ Σ_ρ G_ρ ，  G_ρ = A_ρ Z_ρ A_ρᵀ ，  A_ρ[(p,q),m] = χ_ρ[p,m]χ_ρ[q,m]

算法（BSUM / block Gauss-Seidel）：
  重复：
    for ρ in 0..R-1:
      Rest = tei - Σ_{ρ'≠ρ} G_{ρ'}         # 该 rank 负责的残差
      (χ_ρ, Z_ρ) ← LS-THC(Rest, M)         # 用 L-BFGS 拟合 Rest
    算总 rel_err

初始化：可以给「空 rank」（全零）或「热启动」（从已有解拆）。
"""
import numpy as np
from ls_thc_grad import build_A, solve_Z, compute_grad
from scipy.optimize import minimize


def fit_one_rank(Rest, M, maxiter=80, chi0=None, verbose=False, rank_cap=None):
    """用满矩阵 Z 的 LS-THC 拟合 Rest（N,N,N,N）。返回 (chi, Z)。"""
    N = Rest.shape[0]
    Rmat = Rest.reshape(N * N, N * N)
    tnorm = np.linalg.norm(Rmat)
    if chi0 is None:
        # 从 Rest 的 top-M 奇异向量初始化（秩1投影）
        U, S, _ = np.linalg.svd(Rmat, full_matrices=False)
        B = U[:, :M] * np.sqrt(S[:M])[None, :]
        chi = np.zeros((N, M))
        for m in range(M):
            mat = B[:, m].reshape(N, N)
            mat = (mat + mat.T) / 2
            ev, evec = np.linalg.eigh(mat)
            chi[:, m] = evec[:, -1]
    else:
        chi = chi0.copy()
    chi /= np.maximum(np.linalg.norm(chi, axis=0, keepdims=True), 1e-15)

    def obj(x):
        ch = x.reshape(N, M)
        Z = solve_Z(ch, Rmat, rank_cap)
        A = build_A(ch)
        Re = A @ Z @ A.T - Rmat
        f = 0.5 * float(np.sum(Re * Re))
        g = compute_grad(ch, Z, Rmat, Re)
        return f, g.ravel()

    res = minimize(obj, chi.ravel(), jac=True, method='L-BFGS-B',
                   options=dict(maxiter=maxiter, maxcor=20, ftol=1e-14, gtol=1e-12, maxls=40))
    chi = res.x.reshape(N, M)
    chi /= np.maximum(np.linalg.norm(chi, axis=0, keepdims=True), 1e-15)
    Z = solve_Z(chi, Rmat, rank_cap)
    return chi, Z


def multi_rank(tei, M, R=8, sweeps=3, inner=60, verbose=True, chi_init=None, Z_init=None, S=None, rank_cap=None):
    # 关键：目标张量是 tei + 0.5*(S⊗I + I⊗S) 的「对角位置」版本
    if S is not None:
        N_ = tei.shape[0]
        dg = np.arange(N_)
        tei = tei.copy()
        tei[:, :, dg, dg] = tei[:, :, dg, dg] + 0.5 * S[:, :, None]
        tei[dg, dg, :, :] = tei[dg, dg, :, :] + 0.5 * S[None, :, :]
    N = tei.shape[0]
    Tmat = tei.reshape(N * N, N * N)
    tnorm = np.linalg.norm(Tmat)
    chis = [chi_init[i] if chi_init is not None else None for i in range(R)]
    Zs = [Z_init[i] if Z_init is not None else None for i in range(R)]

    def G_of(chi, Z):
        A = build_A(chi)
        return A @ Z @ A.T

    # 当前各 rank 的贡献
    Gs = []
    for i in range(R):
        if chis[i] is not None and Zs[i] is not None:
            Gs.append(G_of(chis[i], Zs[i]))
        else:
            Gs.append(np.zeros_like(Tmat))

    for sw in range(sweeps):
        for i in range(R):
            Rest = Tmat - (sum(Gs) - Gs[i])
            chi0 = chis[i] if chis[i] is not None else None
            chis[i], Zs[i] = fit_one_rank(Rest.reshape(N, N, N, N), M,
                                          maxiter=inner, chi0=chi0, verbose=False, rank_cap=rank_cap)
            Gs[i] = G_of(chis[i], Zs[i])
        total = sum(Gs)
        err = np.linalg.norm(total - Tmat) / tnorm
        if verbose:
            print(f'  sweep {sw}: rel_err = {err:.8f}', flush=True)
    return chis, Zs, err


if __name__ == '__main__':
    # 玩具：N=8, R=3, M=4
    N, R, M = 8, 3, 4
    rng = np.random.default_rng(0)
    chis0, Zs0 = [], []
    T = np.zeros((N * N, N * N))
    for r in range(R):
        c0 = rng.standard_normal((N, M)); c0 /= np.linalg.norm(c0, axis=0, keepdims=True)
        Rr = rng.standard_normal((M, M)); Z0 = Rr @ Rr.T
        chis0.append(c0); Zs0.append(Z0)
        A = build_A(c0); T += A @ Z0 @ A.T
    T = T.reshape(N, N, N, N)
    print(f'玩具: N={N}, R={R}, M={M}')
    chis, Zs, err = multi_rank(T, M, R=R, sweeps=6, inner=100)
    print(f'⇒ rel_err = {err:.3e}（目标 < 1e-6）')
