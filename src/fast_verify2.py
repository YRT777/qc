"""invsqrt 快速筛选器（多进程）：只查 phase / x / scratch，不统计 Toffoli。

关键优化：km.Simulator 默认 counting_operations=True（统计每个 op 的执行次数，为了算
mean Toffoli）—— 而 mean Toffoli 是电路常数、与 x 无关。筛选时关掉它，快 5 倍。

实测（v22, Q=62, 36686 ops）：
  500 采样   → 0.01s  / ~390 候选/秒（单核）
  全量 313 万 → 16s    / 195,417 x/秒（单核）→ 71.7 亿门/秒
  加 8 进程  → 约 8 倍

用法：
  python3 src/fast_verify2.py <invsqrt.kmb> [--samples 2000] [--workers 8]
  python3 src/fast_verify2.py <invsqrt.kmb> --all
"""
from __future__ import annotations
import argparse, math, os, sys, time
import numpy as np

QC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(QC, 'data/raw/verifiers/invsqrt'))
import kickmix as km
from verify_submission_invsqrt import (validate_registers, to_bits, from_bits,
                                       ProblemSpecInvSqrt, half_turns_to_units)

MAX_X = 3133452
BETA = 1

# 供 fork 的子进程继承
G = {}


def _target_and_tol(xs):
    n = len(xs)
    tgt = np.empty(n, dtype=np.uint64)
    tol = np.empty(n, dtype=np.uint64)
    for i, x in enumerate(xs):
        xf = float(x)
        tgt[i] = np.uint64(round(((BETA / math.sqrt(xf)) % 1.0) * 2**64) % 2**64)
        tol[i] = np.uint64(max(1, round((2**-24) * BETA / math.sqrt(xf) * 2**64)))
    return tgt, tol


def _run_range(lo, hi):
    """模块级函数（fork 子进程可继承全局 G）。"""
    xs_all = G['xs_all']
    tgt = G['tgt']
    tol = G['tol']
    c = G['c']
    x_reg = G['x_reg']
    scratch = G['scratch']
    spec = G['spec']
    bs = G['bs']
    n_fail = 0
    worst_ratio = 0.0
    worst_x = 0
    for start in range(lo, hi, bs):
        xs = xs_all[start:min(start + bs, hi)]
        b = len(xs)
        sim = km.Simulator(batch_size=b, debug_print=False,
                           counting_operations=False, seed=0)
        sim.clear_for_shot()
        sim.write_across_shots(x_reg, to_bits(xs, spec.width))
        sim.do(c)
        if not np.array_equal(from_bits(sim.read_across_shots(x_reg)), xs):
            n_fail += b
            continue
        if len(scratch) and sim.read_across_shots(scratch).any():
            n_fail += b
            continue
        th = np.array([half_turns_to_units(sim.read_shot_phase(i)) for i in range(b)],
                      dtype=np.uint64)
        err = (th - tgt[start:start + b]).view(np.int64)
        used = np.abs(err).view(np.uint64)
        al = tol[start:start + b]
        n_fail += int((used > al).sum())
        ratio = used.astype(np.float64) / al.astype(np.float64)
        m = int(ratio.argmax())
        if ratio[m] > worst_ratio:
            worst_ratio = float(ratio[m])
            worst_x = int(xs[m])
    return n_fail, worst_ratio, worst_x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('kmb')
    ap.add_argument('--samples', type=int, default=2000)
    ap.add_argument('--batch-size', type=int, default=64)
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--all', action='store_true')
    a = ap.parse_args()

    c = km.Circuit.from_file(a.kmb)
    spec = ProblemSpecInvSqrt.for_n_p(10)
    x_reg, scratch = validate_registers(c, spec)
    print(f"电路: Q={c.num_qubits}, ops={len(c)}")

    if a.all:
        xs_all = np.arange(1, MAX_X + 1, dtype=np.uint64)
    else:
        rng = np.random.default_rng(20261110)
        xs_all = np.unique(np.r_[
            np.array([1, 2, 3, 4, 5, 161, MAX_X], dtype=np.uint64),
            rng.integers(1, MAX_X + 1, a.samples).astype(np.uint64)])
    print(f"采样 {len(xs_all):,} 个 x")
    tgt, tol = _target_and_tol(xs_all)

    G.update(xs_all=xs_all, tgt=tgt, tol=tol, c=c, x_reg=x_reg,
             scratch=scratch, spec=spec, bs=a.batch_size)

    t0 = time.time()
    if a.workers > 1 and len(xs_all) > a.batch_size * 4:
        import multiprocessing as mp
        ctx = mp.get_context('fork')
        n_chunk = min(a.workers * 2, max(1, len(xs_all) // a.batch_size))
        bounds = [(len(xs_all) * i // n_chunk, len(xs_all) * (i + 1) // n_chunk)
                  for i in range(n_chunk)]
        with ctx.Pool(a.workers) as pool:
            res = pool.starmap(_run_range, bounds)
        n_fail = sum(r[0] for r in res)
        worst_ratio = max(r[1] for r in res)
        worst_x = next(r[2] for r in res if r[1] == worst_ratio)
    else:
        n_fail, worst_ratio, worst_x = _run_range(0, len(xs_all))
    dt = time.time() - t0

    rate = len(xs_all) / dt if dt > 0 else float('inf')
    print()
    print(f"结果: {'PASS' if n_fail == 0 else 'FAIL'}  失败 {n_fail}/{len(xs_all)}")
    print(f"  worst/tol = {worst_ratio:.10f}（x={worst_x}）")
    print(f"  耗时 {dt:.3f}s，{rate:,.0f} x/秒，{a.workers} worker")
    print(f"  吞吐 {len(c) * rate / 1e9:.2f} 亿门/秒")


if __name__ == '__main__':
    main()
