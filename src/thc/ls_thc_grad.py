"""LS-THC with analytic gradient.

目标：min_{chi, Z}  f = 0.5 ||Tmat - A Z A^T||_F^2
      A[(p,q), m] = chi[p,m] chi[q,m]

梯度推导（对 chi[p,m]）：
  R = A Z A^T - Tmat                      （残差）
  dA/dchi[p,m] 的 (p,q) 行 = delta_m * chi[q,m]，且 (q,p) 行同理（A 对称于 pq）
  记 Rz = R A Z^T 和 RzT = R^T A Z（利用对称性可合并）
  g[p,m] = 2 * sum_q R[(p,q),(:, :)] 收缩...
  实用形式（见 compute_grad）：g = 2*(R @ (A Z^T) + R.T @ (A Z)) 的 (p,q) 折叠

为稳妥，这里用「显式收缩」：
  AZt[(s,t),m] = sum_n A[(s,t),n] Z[n,m]
  g1[p,m] = sum_{q,s,t} R[(p,q),(s,t)] * chi[q,m] * AZt[(s,t),m]
  g2[p,m] = sum_{q,s,t} R[(p,q),(s,t)] * chi[t,m] * AZt[(p,q),m]   （对称，g2 == g1）
  g = 2 * g1 （因 A 对称，两项相等）
"""
import numpy as np
from scipy.optimize import minimize


def build_A(chi):
    """chi: (N, M) → A: (N*N, M)"""
    N, M = chi.shape
    return np.einsum('pm,qm->pqm', chi, chi).reshape(N * N, M)


def solve_Z(chi, Tmat, rank_cap=None):
    """固定 chi，解 min ||A Z A^T - Tmat||：正规方程 (S⊙S) Z (S⊙S) = A^T Tmat A

    rank_cap: 若非 None，把 Z 截断到秩 <= rank_cap（约束 submission 的 C 上限）。
    """
    N, M = chi.shape
    A = build_A(chi)
    S = chi.T @ chi
    B = A.T @ Tmat @ A
    W = S * S
    W = W + 1e-12 * np.trace(W) / M * np.eye(M)
    Z = np.linalg.solve(W, np.linalg.solve(W, B.T).T)
    Z = (Z + Z.T) / 2
    if rank_cap is not None and rank_cap < M:
        ev, V = np.linalg.eigh(Z)
        idx = np.argsort(np.abs(ev))[-rank_cap:]
        Z = (V[:, idx] * ev[idx]) @ V[:, idx].T
    return Z


def compute_grad(chi, Z, Tmat, R=None):
    """解析梯度：d f / d chi[p,m]，f = 0.5||A Z A^T - Tmat||^2"""
    N, M = chi.shape
    A = build_A(chi)
    if R is None:
        R = A @ Z @ A.T - Tmat
    AZt = A @ Z                                   # (N², M)
    # g1[p,m] = sum_{q,s,t} R[(p,q),(s,t)] * chi[q,m] * AZt[(s,t),m]
    # V[(p,q),m] = sum_st R[(p,q),(st)] AZt[(st),m]
    V = (R.reshape(N * N, N * N) @ AZt).reshape(N, N, M)
    # 再对 q 收缩 chi：g[p,m] = sum_q V[p,q,m] chi[q,m]
    g = 2.0 * np.einsum('pqm,qm->pm', V, chi, optimize=True)
    return g


def ls_thc_lbfgs(T, M, maxiter=80, seed=0, verbose=True, init='svd'):
    N = T.shape[0]
    Tmat = T.reshape(N * N, N * N)
    tnorm = np.linalg.norm(Tmat)
    if init == 'svd':
        U, S, _ = np.linalg.svd(Tmat, full_matrices=False)
        B = U[:, :M] * np.sqrt(S[:M])[None, :]
        chi = np.zeros((N, M))
        for m in range(M):
            mat = (B[:, m].reshape(N, N) + B[:, m].reshape(N, N).T) / 2
            ev, evec = np.linalg.eigh(mat)
            chi[:, m] = evec[:, -1]
    else:
        rng = np.random.default_rng(seed)
        chi = rng.standard_normal((N, M))
    chi /= np.maximum(np.linalg.norm(chi, axis=0, keepdims=True), 1e-15)

    hist = []

    def obj(x):
        ch = x.reshape(N, M)
        Z = solve_Z(ch, Tmat)
        A = build_A(ch)
        R = A @ Z @ A.T - Tmat
        f = 0.5 * float(np.sum(R * R))
        g = compute_grad(ch, Z, Tmat, R)
        return f, g.ravel()

    x0 = chi.ravel().copy()
    res = minimize(obj, x0, jac=True, method='L-BFGS-B',
                   options=dict(maxiter=maxiter, maxcor=20, ftol=1e-14, gtol=1e-12,
                                maxls=40))
    chi = res.x.reshape(N, M)
    chi /= np.maximum(np.linalg.norm(chi, axis=0, keepdims=True), 1e-15)
    Z = solve_Z(chi, Tmat)
    A = build_A(chi)
    rel = np.linalg.norm(A @ Z @ A.T - Tmat) / tnorm
    if verbose:
        print(f'  L-BFGS: nit={res.nit} nfev={res.nfev} f={res.fun:.6e} rel_err={rel:.8f}', flush=True)
    return chi, Z, rel


if __name__ == '__main__':
    N, Mtrue = 6, 5
    rng = np.random.default_rng(0)
    chi0 = rng.standard_normal((N, Mtrue))
    chi0 /= np.linalg.norm(chi0, axis=0, keepdims=True)
    Rr = rng.standard_normal((Mtrue, Mtrue)); Z0 = Rr @ Rr.T
    A = build_A(chi0)
    T = (A @ Z0 @ A.T).reshape(N, N, N, N)
    print(f'玩具（满矩阵 Z）: N={N}, M={Mtrue}')
    chi, Z, rel = ls_thc_lbfgs(T, Mtrue, seed=1)
    print(f'⇒ rel_err = {rel:.3e}（目标 < 1e-6）')
