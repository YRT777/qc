"""统一的数据入口：一律走官方 scoreinfra，不自己解析 FCIDUMP。

教训（2026-11-01）：自己写的 8-fold 对称化让 tei 差 0.4478，
导致 error_2 从 0.02 变成 0.448（22 倍）。官方 load_reference 才是权威。
"""
import sys
from pathlib import Path
import numpy as np

VERIFIER_DIR = Path(__file__).resolve().parents[2] / 'data/raw/verifiers/dfthcsos'
if str(VERIFIER_DIR) not in sys.path:
    sys.path.insert(0, str(VERIFIER_DIR))

from scoreinfra.reference import load_reference, load_fixed_shifts  # noqa: E402

__all__ = ['load_all', 'reconstruct_metrics']

def load_all(fcidump=None):
    """返回 (ref, shifts)。shifts 含 H1_I/Hsym_lower/S/beta_1（S、beta 从 npz 补）。"""
    f = Path(fcidump) if fcidump else VERIFIER_DIR / 'FeMoCo76o113e.fcidump'
    sh = dict(load_fixed_shifts())
    raw = np.load(VERIFIER_DIR / 'FeMoCo76o113e.fixed_shifts.npz')
    sh['S'] = raw['S']; sh['beta_1'] = float(raw['beta_1'])
    return load_reference(f), sh

def reconstruct_metrics(U, W, H2_I, S, ref, N=76):
    """按官方口径算 error_2（只在对角位置减 S）。返回 (error_2, lambda_h2)。"""
    import types
    V = VERIFIER_DIR / 'scoreinfra/dfthc_math.py'
    m = types.ModuleType('dm'); m.__file__ = str(V); sys.modules['dm'] = m
    exec(compile(V.read_text(encoding='utf-8'), str(V), 'exec'), m.__dict__)
    X = m.reconstruct_x(U, W)
    X = np.tril(X) + np.swapaxes(np.tril(X, -1), -1, -2)
    G = m.reconstruct_h2(X)
    dg = np.arange(N)
    d = G - ref['tei']
    d[:, :, dg, dg] = d[:, :, dg, dg] - 0.5 * S[:, :, None]
    d[dg, dg, :, :] = d[dg, dg, :, :] - 0.5 * S[None, :, :]
    # 注意：H2_I 已经是 w_B = W_big + Σw，传给 lambda_h2 的第二个参数要还原成 W_big
    W_big = H2_I - np.sum(W, axis=1)
    return float(np.linalg.norm(d.ravel())), m.lambda_h2(W, W_big)


def evaluate_full(U, W, H2_I, angle_words=None, tree_edges=None, brot=None, ref_npz=None):
    """完整评估（四项全查）。给定 U/W/H2 时用 angle_words 重建 u（与官方一致）。

    返回 dict：error_1 / error_2 / Lambda / E_SOS / E_gap / lambda_eff / gap_in_domain / ok
    """
    import verify as _V
    if ref_npz is None:
        raise ValueError('ref_npz 必须给（含 angle_words/tree_edges/brot 的 npz 路径）')
    import numpy as _np
    base = dict(_np.load(ref_npz))
    base['U'] = U; base['W'] = W; base['H2_I'] = H2_I
    if angle_words is not None: base['angle_words'] = angle_words
    if tree_edges is not None: base['tree_edges'] = tree_edges
    if brot is not None: base['brot'] = brot
    inp = _V.load_inputs(base)
    r = _V.evaluate_words(inp, base['angle_words'], base['tree_edges'], int(base['brot']))
    r['ok'] = bool(r['error_1'] <= 0.020 and r['error_2'] <= 0.020
                   and r['gap_in_domain'] and r['Lambda'] > 49.0)
    return r
