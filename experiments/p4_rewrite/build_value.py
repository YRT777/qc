"""从零造 invsqrt 的值计算零件（不抄现有电路）。

设计（docs/233 §9）：
  m ∈ [1,2)，地址取高 b 位，δ 取低位
  y = a(addr) + b(addr)·δ + c(addr)·δ²
  表：256 项 × 72 位（a,b,c 各 24 位）
  QROM：官方 QROM 结构（每个内部节点 1 CCX，del_and 用 HMR）
  乘法：schoolbook / Karatsuba 可选

本脚本只造「值计算」部分（不含 41 个 rotation），目的是**实测真实的 Q 和 T**，
用来校准 docs/233 里的估算（估算说 Q=87~134，盈亏平衡 Q=83.3）。

用法：
  python3 experiments/p4_rewrite/build_value.py --bits 8 --mode linear
"""
from __future__ import annotations
import os, sys, argparse
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'data/raw/verifiers/dfthcsos/example_submission'))
import kickmix as km


# ---------- 1. 系数表 ----------
def make_coeffs(bits: int, prec: int = 24):
    """m ∈ [1,2) 分 2^bits 段，每段最小二乘拟合 a + b·δ（相对误差加权）。
    返回 (a, b) 两个 (2^bits,) 的整数数组，量化到 prec 位（Q(prec) 定点）。"""
    n = 2 ** bits
    h = 1.0 / n
    A = np.zeros(n, dtype=np.int64)
    B = np.zeros(n, dtype=np.int64)
    scale = 2 ** prec
    for k in range(n):
        lo = 1.0 + k * h
        c = lo + h / 2
        t = np.linspace(-1, 1, 24)
        m = c + 0.5 * h * t
        f = 1.0 / np.sqrt(m)
        V = np.vander(t, 2, increasing=True)
        coef, *_ = np.linalg.lstsq(V / f[:, None], np.ones_like(f), rcond=None)
        a_val = coef[0]           # 在 t=0（段中心）处的值
        b_val = coef[1] / (0.5 * h)   # dy/dm
        A[k] = int(round(a_val * scale))
        # b 是负数（约 -0.5/（段的中心）），用有符号偏移存：b' = b + 1，范围 [0,1)
        B[k] = int(round((b_val + 1.0) * scale))
    return A, B


# ---------- 2. QROM（复用官方 node 结构） ----------
def build_qrom(builder, sel_bits, table, out_regs, tag):
    """table: (rows, cols) 的整数数组，cols 个输出寄存器（每个 out_regs[i] 的位宽）。
    返回新建的 circuit（用 builder 累积）。"""
    rows = table.shape[0]
    n = (rows - 1).bit_length()
    assert len(sel_bits) == n, (len(sel_bits), n)
    anc = builder.alloc_qubits(n - 1) if n > 1 else []
    bits = list(reversed(sel_bits))          # 最高位在前

    def load(row, control):
        for j, reg in enumerate(out_regs):
            v = int(table[row, j])
            for b in range(len(reg)):
                if (v >> b) & 1:
                    builder.cx(control, reg[b])

    def node(control, level, lo, hi):
        if lo >= rows:
            return
        if hi <= rows and (hi - lo == 1 or np.all(table[lo:hi] == table[lo])):
            load(lo, control)
            return
        mid = (lo + hi) // 2
        if rows <= mid:
            node(control, level + 1, lo, mid)
            return
        bit, a = bits[level], anc[level - 1]
        builder.x(bit)
        builder.init_and(control, bit, a)
        builder.x(bit)
        node(a, level + 1, lo, mid)
        builder.cx(control, a)
        node(a, level + 1, mid, hi)
        builder.del_and(control, bit, a)

    half = 1 << (n - 1)
    builder.x(bits[0])
    node(bits[0], 1, 0, half)
    builder.x(bits[0])
    node(bits[0], 1, half, 2 * half)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bits', type=int, default=8)
    ap.add_argument('--prec', type=int, default=24)
    ap.add_argument('--out', default=os.path.join(ROOT, 'experiments/p4_rewrite/value.kmb'))
    a = ap.parse_args()

    print(f"=== 从零造值计算零件：{a.bits} 位地址 × {a.prec} 位系数 ===")
    A, B = make_coeffs(a.bits, a.prec)
    print(f"  系数表：{len(A)} 项 × 2 个 {a.prec} 位系数")
    print(f"  a 范围：{A.min()} .. {A.max()}    b' 范围：{B.min()} .. {B.max()}")

    b = km.CircuitBuilder()
    sel = b.create_quantum_register(a.bits, 'selection')
    ra = b.create_quantum_register(a.prec, 'coef_a')
    rb = b.create_quantum_register(a.prec, 'coef_b')
    build_qrom(b, sel, np.stack([A, B], axis=1), [ra, rb], 'tbl')
    c = b.finish_circuit()
    st = c.operation_statistics()
    print(f"\n  QROM 只能：Q = {c.num_qubits}  静态 T = {int(st.num_toffoli_like)}  ops = {len(c)}")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    c.to_file(a.out, format='kmb')
    print(f"  已写 {a.out}")
    print(f"\n  ⚠️ 这只是「查表」零件，不含乘法/加法/rotation。")
    print(f"     官方 QROM 的 ancilla 只要 n-1={a.bits-1} 个，所以 Q ≈ {a.bits} + 2×{a.prec} + {a.bits-1} = {a.bits + 2*a.prec + a.bits - 1}")


if __name__ == '__main__':
    main()
