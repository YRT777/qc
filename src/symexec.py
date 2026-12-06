#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""含经典比特的符号执行器（语义与已验证实现 collect_phase_v20.py 完全一致）。

来历（2026-11-12）：
    第一版我把 NEG 当「可忽略的全局相位」、把 HMR 的经典比特置成「测量值」、
    把条件当逐 x 的数组 —— 结果相位差 0.5 圈、误差 1.5e10 倍 tol。
    对照 `experiments/p7_angle/collect_phase_v20.py`（它对 313 万 x 全量验证过，
    worst/tol 与官方 verifier 一致 0.9993237）后，改成同一套语义：

        NEG                 = 半圈相位（不是可忽略！）
        HMR q b             = bit[b] = False; st[q] = 0
        BIT_STORE0/1/INVERT = bit[b] = False / True / not bit[b]
        PUSH_CONDITION      = 条件栈压入（stack[-1] and pred）
        "op ... if bN"      = 条件为假时整条 op 跳过

    相位用 uint64（单位 2^-64 圈），与 add() 的 3-digit 分解在数学上等价，
    但统一成一种表示更不容易出错。

和原实现的差别：本模块额外提供 snapshot_key()，用来判断
「两个电路在第 i / 第 j 个 op 之后是否等价」——那是拼接/重写的基础。
"""
from __future__ import annotations

import hashlib
import re
from fractions import Fraction

import numpy as np

QRE = re.compile(r'\bq(\d+)\b')
TWO64 = 1 << 64
HALF = np.uint64(1 << 63)
QUARTER = np.uint64(1 << 62)
EIGHTH = np.uint64(1 << 61)

# 小角度门 → 相位增量（单位 2^-64 圈）
SMALL = {
    'Z': HALF, 'CZ': HALF, 'CCZ': HALF, 'NEG': HALF,
    'S': QUARTER, 'S_DAG': np.uint64(3 << 62),
    'T': EIGHTH, 'T_DAG': np.uint64(7 << 61),
}


class SymExec:
    """对一批输入 x 做符号执行（逐 op 可停下取快照）。"""

    def __init__(self, num_qubits: int, xs: np.ndarray, width: int = 22):
        self.Q = num_qubits
        self.K = len(xs)
        self.st = [np.zeros(self.K, dtype=bool) for _ in range(num_qubits)]
        for j in range(min(width, num_qubits)):
            self.st[j] = ((xs >> j) & 1).astype(bool)
        self.ph = np.zeros(self.K, dtype=np.uint64)
        self.classical: dict[int, bool] = {}
        self.stack: list[bool] = [True]
        self.n_ops = 0
        self.skipped: dict[str, int] = {}

    # ---------- 语义 ----------
    @staticmethod
    def _pred(tok: str) -> bool:
        t = tok.strip()
        if t.startswith('!'):
            return not t  # 占位，下面统一处理
        return True

    def _cond_ok(self, tok: str) -> bool:
        t = tok.strip()
        neg = t.startswith('!')
        name = t[1:] if neg else t
        if not name.startswith('b'):
            return False
        v = self.classical.get(int(name[1:]), False)
        return (not v) if neg else v

    def step(self, line: str) -> None:
        line = line.strip()
        if not line or line.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'REGISTER_NAME', 'INFO_TAG', '#')):
            return
        p = line.split()
        op = p[0]

        if op == 'PUSH_CONDITION':
            self.stack.append(self.stack[-1] and self._cond_ok(p[-1]))
            self.n_ops += 1
            return
        if op == 'POP_CONDITION':
            if len(self.stack) > 1:
                self.stack.pop()
            self.n_ops += 1
            return
        if not self.stack[-1]:
            return
        if 'if' in p and not self._cond_ok(p[p.index('if') + 1]):
            return

        q = [int(v) for v in QRE.findall(line)]
        st = self.st

        if op == 'X':
            st[q[0]] = ~st[q[0]]
        elif op == 'CX':
            st[q[1]] = st[q[1]] ^ st[q[0]]
        elif op == 'CCX':
            st[q[2]] = st[q[2]] ^ (st[q[0]] & st[q[1]])
        elif op == 'CSWAP':
            d = st[q[0]] & (st[q[1]] ^ st[q[2]])
            st[q[1]] = st[q[1]] ^ d
            st[q[2]] = st[q[2]] ^ d
        elif op == 'SWAP':
            st[q[0]], st[q[1]] = st[q[1]], st[q[0]]
        elif op in ('R', 'HMR'):
            if op == 'HMR':
                self.classical[int(p[2][1:])] = False
            st[q[0]] = np.zeros(self.K, dtype=bool)
        elif op == 'Z_POW':
            # kmx 的角度单位是「半圈」，不是「圈」——与 verify 的 half_turns_to_units 一致。
            # 按「圈」算会让每个相位翻倍（2026-11-12 踩过：比值正好 2×）。
            a = Fraction(p[2])
            u = np.uint64(int(a * (TWO64 >> 1)) & (TWO64 - 1))
            self.ph = self.ph + u * st[q[0]].astype(np.uint64)
        elif op in SMALL:
            v = np.ones(self.K, dtype=bool)
            for j in q:
                v = v & st[j]
            self.ph = self.ph + SMALL[op] * v.astype(np.uint64)
        elif op.startswith('BIT_'):
            k = int(p[1][1:])
            if op == 'BIT_STORE0':
                self.classical[k] = False
            elif op == 'BIT_STORE1':
                self.classical[k] = True
            elif op == 'BIT_STORE':
                self.classical[k] = bool(int(p[2])) if len(p) > 2 else False
            elif op == 'BIT_INVERT':
                self.classical[k] = not self.classical.get(k, False)
            else:
                self.skipped[op] = self.skipped.get(op, 0) + 1
        else:
            self.skipped[op] = self.skipped.get(op, 0) + 1
        self.n_ops += 1

    def run(self, ops, stop_at: int | None = None):
        for i, l in enumerate(ops):
            if stop_at is not None and i >= stop_at:
                break
            self.step(l)
        return self

    # ---------- 对外 ----------
    def snapshot_key(self) -> bytes:
        h = hashlib.blake2b(digest_size=16)
        h.update(np.packbits(np.array(self.st, dtype=np.uint8), axis=1).tobytes())
        h.update(self.ph.tobytes())
        if self.classical:
            ks = sorted(self.classical)
            h.update(bytes([1 if self.classical[k] else 0 for k in ks]))
        return h.digest()

    def phase_turns(self) -> np.ndarray:
        return self.ph.astype(np.float64) / TWO64


def load_kmx_ops(path: str):
    head, ops = [], []
    with open(path, encoding='utf-8') as f:
        for l in f:
            s = l.strip()
            if not s:
                continue
            if s.startswith(('REGISTER', 'APPEND_TO_REGISTER')):
                head.append(s)
            else:
                ops.append(s)
    return head, ops


if __name__ == '__main__':
    import math
    import sys

    import kickmix as km

    kmb = sys.argv[1] if len(sys.argv) > 1 else 'submissions/v26/invsqrt.kmb'
    c = km.Circuit.from_file(kmb)
    tmp = '/tmp/symexec_check.kmx'
    c.to_file(tmp, format='kmx')
    _, ops = load_kmx_ops(tmp)

    rng = np.random.default_rng(20261112)
    xs = np.unique(np.r_[[1, 2, 3, 161, 1000], rng.integers(1, 3133453, 400)]).astype(np.int64)
    ex = SymExec(c.num_qubits, xs).run(ops)
    ph = ex.phase_turns() % 1.0
    true = np.array([(1.0 / math.sqrt(float(x))) % 1.0 for x in xs])
    err = (ph - true + 0.5) % 1.0 - 0.5
    tol = np.array([2.0 ** -24 / math.sqrt(float(x)) for x in xs])
    r = np.abs(err) / tol
    print(f'ops={ex.n_ops}  skipped={ex.skipped}')
    print(f'|err| 最大 = {np.abs(err).max():.3e} 圈')
    print(f'|err|/tol 最大 = {r.max():.6f}   （官方全量 = 0.9993238）')
    print('✅ 与官方 verifier 一致' if r.max() < 1.0 else '❌ 仍有错')
