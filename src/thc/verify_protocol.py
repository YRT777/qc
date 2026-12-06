"""数学验证协议（四协议）。每次推完公式/写完优化器，先跑这四条再往下。

协议 1：梯度 vs 中心差分（只动单个变量！）
协议 2：与官方实现对拍（evaluate_full 逐位一致）
协议 3：玩具实例精确解（已知答案的小规模）
协议 4：全指标检查（四项 + 边界，缺一不可）

历史教训（2026-11-01/02）：
- λ_H2 重复加 Σw（用错变量）        → 协议 2 抓到
- error_2 漏 S 位移                  → 协议 2 抓到
- 零空间 143 vs 76（逻辑错）         → 只能靠「手工推导 + 玩具验证」
- w_B=0 降 λ（只看 error_2/λ）       → 协议 4 抓到
- 数值差分测试把两个变量一起动（6 vs 3）→ 协议 1 的写法要求「只动单个」
"""
import numpy as np


# ---------------- 协议 1：梯度 vs 中心差分 ----------------

def assert_grad_matches_fd(f, grad, x, h=1e-6, rtol=2e-4, atol=1e-6, name=''):
    """f: x -> float；grad: x -> 同形状梯度。只动**单个**元素（这是关键）。"""
    x = np.asarray(x, dtype=np.float64)
    g = np.asarray(grad(x), dtype=np.float64)
    assert g.shape == x.shape, f'{name}: grad 形状 {g.shape} != x {x.shape}'
    num = np.zeros_like(x)
    it = np.nditer(x, flags=['multi_index'])
    while not it.finished:
        i = it.multi_index
        xp = x.copy(); xp[i] += h
        xm = x.copy(); xm[i] -= h
        num[i] = (f(xp) - f(xm)) / (2 * h)
        it.iternext()
    ok = np.allclose(g, num, rtol=rtol, atol=atol)
    if not ok:
        bad = np.unravel_index(np.argmax(np.abs(g - num)), g.shape)
        raise AssertionError(
            f'{name}: 梯度不符 解析={g[bad]:.8g} 数值={num[bad]:.8g} '
            f'相对差={abs(g[bad]-num[bad])/max(abs(num[bad]),1e-12):.2e} at {bad}')
    return True


# ---------------- 协议 2：与官方对拍 ----------------

def assert_matches_official(U, W, H2_I, ref_npz, expect, tol=1e-7, name=''):
    """expect: dict 含 error_1/error_2/Lambda/lambda_eff 的官方值。"""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from reference import evaluate_full
    r = evaluate_full(U, W, H2_I, ref_npz=ref_npz)
    for k, v in expect.items():
        got = r[k]
        if isinstance(v, float) and v != 0:
            rel = abs(got - v) / abs(v)
            assert rel <= tol, f'{name}: {k} 官方={v:.10g} 我方={got:.10g} 相对差={rel:.2e}'
        else:
            assert got == v, f'{name}: {k} 官方={v} 我方={got}'
    return r


# ---------------- 协议 3：玩具实例精确解 ----------------

def assert_toy_exact(build_and_solve, N, M, tol=1e-6, seeds=(0, 1, 2), name=''):
    """build_and_solve(seed) -> (重建误差, 附加信息)。多 seed 都要过。"""
    for s in seeds:
        err, info = build_and_solve(s)
        assert err <= tol, f'{name}: seed={s} 玩具误差 {err:.3e} > {tol:.0e}（{info}）'
    return True


# ---------------- 协议 4：全指标检查 ----------------

LIMITS = dict(error_1=0.020, error_2=0.020, Lambda_min=49.0, Lambda_max=2.0 * 49.0 if False else 1e9)


def assert_all_metrics(r, name=''):
    """r: evaluate_full 的返回。四项全查，缺一不可。"""
    assert r['error_1'] <= LIMITS['error_1'], f'{name}: error_1={r["error_1"]:.6g} > 0.02'
    assert r['error_2'] <= LIMITS['error_2'], f'{name}: error_2={r["error_2"]:.6g} > 0.02'
    assert r['Lambda'] > LIMITS['Lambda_min'], f'{name}: Lambda={r["Lambda"]:.6g} <= 49'
    assert r['gap_in_domain'], f'{name}: gap 不在域内'
    assert np.isfinite(r['lambda_eff']), f'{name}: lambda_eff 非有限'
    return True


# ---------------- 自测 ----------------

if __name__ == '__main__':
    print('=== 协议 1 自测：故意写错的梯度应被抓 ===')
    A = np.array([[2.0, -3.0], [0.5, 4.0]])

    def f(x):
        return float(0.25 * np.sum((np.abs(x).sum(axis=1) + 1.0) ** 2))

    def grad_right(x):
        s = np.abs(x).sum(axis=1) + 1.0
        return 0.5 * s[:, None] * np.sign(x)

    def grad_wrong(x):   # 故意漏掉 0.5
        s = np.abs(x).sum(axis=1) + 1.0
        return s[:, None] * np.sign(x)

    assert_grad_matches_fd(f, grad_right, A, name='λ_H2 正确梯度')
    print('  ✓ 正确梯度通过')
    try:
        assert_grad_matches_fd(f, grad_wrong, A, name='λ_H2 错误梯度')
        print('  ✗ 错误梯度竟然通过了！')
    except AssertionError as e:
        print(f'  ✓ 错误梯度被抓：{str(e)[:80]}')

    print()
    print('=== 协议 4 自测 ===')
    good = dict(error_1=0.0125, error_2=0.0199, Lambda=284.5, gap_in_domain=True, lambda_eff=47.0)
    assert_all_metrics(good, name='正常')
    print('  ✓ 正常指标通过')
    bad = dict(good); bad['error_1'] = 32.09
    try:
        assert_all_metrics(bad, name='w_B=0 假信号')
        print('  ✗ 假信号竟然通过了！')
    except AssertionError as e:
        print(f'  ✓ 假信号被抓：{str(e)[:70]}')

    print()
    print('=== 协议 2 自测（对拍 Lera 的包）===')
    import sys
    from pathlib import Path
    P = Path(__file__).resolve().parents[2] / 'data/raw/public_parts/scan_1102/busya_out/dfthcsos/submission.npz'
    if P.exists():
        z = np.load(P)
        expect = dict(error_1=0.012549401807189511, error_2=0.019999999780110314,
                      Lambda=284.53195711210526, lambda_eff=47.03723149531582)
        assert_matches_official(z['U'], z['W'], z['H2_I'], P, expect, tol=1e-7, name='Lera C40')
        print('  ✓ 与官方逐位一致（4 项）')
    else:
        print('  （跳过：找不到 npz）')
