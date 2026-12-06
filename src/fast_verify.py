"""invsqrt 快速筛选器：只查 phase / x / scratch，不统计 Toffoli。

用途：agent 搜索时的「秒级筛选」。命中后再用官方 verifier 全量确认。

关键优化：km.Simulator 默认 counting_operations=True（统计每个 op 的执行次数），
那是为了算 mean Toffoli —— 而 mean Toffoli 是电路的常数，与 x 无关。
筛选阶段关掉它，能省大量时间。

用法：
  python3 src/fast_verify.py <invsqrt.kmb> [--samples 20000] [--workers 8]
"""
from __future__ import annotations
import argparse, math, os, sys, time
import numpy as np

QC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(QC, 'data/raw/verifiers/invsqrt'))
import kickmix as km
from verify_submission_invsqrt import (validate_registers, to_bits, from_bits, ProblemSpecInvSqrt, half_turns_to_units)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('kmb')
    ap.add_argument('--samples', type=int, default=20000, help='采样的 x 个数')
    ap.add_argument('--batch-size', type=int, default=64)
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--all', action='store_true', help='跑全部 3133452 个 x')
    a = ap.parse_args()

    MAX_X = 3133452
    BETA = 1
    c = km.Circuit.from_file(a.kmb)
    print(f"电路: Q={c.num_qubits}, ops={len(c)}")

    # 用官方函数拿寄存器
    spec = ProblemSpecInvSqrt.for_n_p(10)
    x_reg, scratch = validate_registers(c, spec)

    # 采样 x
    if a.all:
        xs_all = np.arange(1, MAX_X + 1, dtype=np.uint64)
    else:
        rng = np.random.default_rng(20261110)
        xs_all = np.unique(np.r_[
            np.array([1, 2, 3, 4, 161, MAX_X], dtype=np.uint64),      # 边界 + 历史最坏点
            rng.integers(1, MAX_X + 1, a.samples).astype(np.uint64)
        ])
    print(f"采样 {len(xs_all):,} 个 x")

    # 目标相位（2^-64 turns）与容差
    from fractions import Fraction
    def to_units(x):
        # target = beta/sqrt(x)，用整数 sqrt 的 64 位定点
        # 与官方一致：round(beta/sqrt(x) * 2^64)
        num = BETA
        # 用高精度：计算 floor(sqrt(x) * 2^64 / ...) 复杂，这里用 float 再舍入（误差 < 2^-40，够筛选）
        v = (BETA / math.sqrt(x)) % 1.0
        return np.uint64(round(v * 2**64) % 2**64)
    def tol_units(x):
        v = (2**-24) * BETA / math.sqrt(x)
        return np.uint64(max(1, round(v * 2**64)))
    target = np.array([to_units(float(x)) for x in xs_all], dtype=np.uint64)
    tol = np.array([tol_units(float(x)) for x in xs_all], dtype=np.uint64)

    t0 = time.time()
    n_fail = 0
    worst_ratio = 0.0
    worst_x = 0
    for start in range(0, len(xs_all), a.batch_size):
        xs = xs_all[start:start + a.batch_size]
        b = len(xs)
        sim = km.Simulator(batch_size=b, debug_print=False,
                           counting_operations=False, seed=0)   # ← 关键：关掉统计
        sim.clear_for_shot()
        sim.write_across_shots(x_reg, to_bits(xs, spec.width))
        sim.do(c)
        # x 必须恢复
        back = sim.read_across_shots(x_reg)
        if not np.array_equal(from_bits(back), xs):
            print(f"❌ x 未恢复（batch at {start}）"); n_fail += b; continue
        # scratch 必须归零
        if scratch:
            if sim.read_across_shots(scratch).any():
                print(f"❌ scratch 未归零（batch at {start}）"); n_fail += b; continue
        # 相位
        th = np.array([half_turns_to_units(sim.read_shot_phase(i)) for i in range(b)],
                      dtype=np.uint64)
        tgt = target[start:start + b]
        err = (th - tgt).view(np.int64)
        used = np.abs(err).view(np.uint64)
        al = tol[start:start + b]
        bad = used > al
        if bad.any():
            n_fail += int(bad.sum())
        ratio = used.astype(np.float64) / al.astype(np.float64)
        if ratio.max() > worst_ratio:
            worst_ratio = float(ratio.max())
            worst_x = int(xs[int(ratio.argmax())])
    dt = time.time() - t0
    print(f"\n结果: {'PASS' if n_fail == 0 else 'FAIL'}  失败 {n_fail}/{len(xs_all)}")
    print(f"  worst/tol = {worst_ratio:.10f}（x={worst_x}）")
    print(f"  耗时 {dt:.2f}s（{len(xs_all)/dt:,.0f} x/秒）")
    print(f"  折算全量 313 万：{MAX_X/dt*len(xs_all)/1e0/len(xs_all):.0f}s"
          f" ≈ {MAX_X/(len(xs_all)/dt):.0f}s")


if __name__ == '__main__':
    main()
