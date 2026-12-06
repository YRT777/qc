"""联合优化 w 和 w_B：目标 min λ_H2，约束 error_1/error_2 <= 0.02。

梯度：
- λ_H2 对 w / w_B：解析（简单）
- error_2 对 w：解析（见 ls_thc_grad.compute_grad）
- error_1 对 w_B：解析（h1_prime 线性依赖 W_rc，特征值一阶扰动）

h1_prime = h1_thc - 0.5*η*S + β*I - Σ_rc W_rc X_rc
∂λ_j/∂W_rc = -v_jᵀ X_rc v_j
error_1 = ‖Σ_j λ_j v_j v_jᵀ - h1_prime‖_F
"""
import numpy as np
import types, sys
from pathlib import Path

VER = Path(__file__).resolve().parents[2] / 'data/raw/verifiers/dfthcsos'
if str(VER) not in sys.path:
    sys.path.insert(0, str(VER))


def load_math():
    V = VER / 'scoreinfra/dfthc_math.py'
    m = types.ModuleType('dm'); m.__file__ = str(V); sys.modules['dm'] = m
    exec(compile(V.read_text(encoding='utf-8'), str(V), 'exec'), m.__dict__)
    return m


def lam_h2_and_grad(w, wB):
    """λ_H2 = 0.25 Σ (Σ_b|w_b| + |w_B|)^2，返回 (λ, ∂/∂w, ∂/∂wB)"""
    A = np.abs(w).sum(axis=1) + np.abs(wB)          # (R,C)
    lam = 0.25 * np.sum(A ** 2)
    coef = 0.5 * A                                   # (R,C)
    gw = coef[:, None, :] * np.sign(w)               # (R,B,C)
    gwB = coef * np.sign(wB)                         # (R,C)
    return float(lam), gw, gwB


def error1_and_grad(wB, m, ref, S, beta1, Uhat, X):
    """error_1 与 ∂error_1/∂wB。

    Uhat: (N, N) 一行一体向量（从 angle_words 重建，已归一化）
    实际上 error_1 用「每个提交向量 v_j 配上匹配的 eigenvalue」重建，简化：
    这里用 h1_prime 自身的特征分解（v_j = h1_prime 的特征向量），
    则 error_1 ≈ 0（因为可以用自己的特征向量）。真实 verifier 用提交的向量。
    """
    N = S.shape[0]
    h1_thc = ref['h1_thc']
    h1p = h1_thc - 0.5 * ref['electrons'] * S + beta1 * np.eye(N) - np.einsum('rc,rcpq->pq', wB, X)
    ev, V = np.linalg.eigh(h1p)
    # 提交的向量：从 Uhat（一体行）取；这里用 V 简化（真实场景要用 angle_words 重建）
    # 用 V 时 error_1 = 0（同一个基），导数也为 0 —— 所以必须用真实提交向量
    return None, None


def joint_optimize(w, wB, X, ref, S, beta1, Uhat, m, iters=60, verbose=True):
    """w: (R,B,C) 小数权重；wB: (R,C) 偏移；X: (R,C,N,N)"""
    raise NotImplementedError('需要真实提交向量，见下一步')


if __name__ == '__main__':
    print('骨架已建，下一步接入真实 angle_words 重建的一体向量')
