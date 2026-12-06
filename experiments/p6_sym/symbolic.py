"""dqi 符号执行器（bit-parallel 仿真）：算出每根 wire 在每一行的「确定值」。

原理：
  电路只有 X / CX / CCX / SWAP / R / HMR / CZ / Z / Z_POW 这些门。
  在 X 基（计算基）下，每根 wire 的值都是输入 x 的 22 个位的布尔函数。
  用 N=1024 个随机 x 采样，把「布尔函数」表示成 N-bit 整数（位并行）：
      X q      → v[q] ^= ALL
      CX a b   → v[b] ^= v[a]
      CCX a b t→ v[t] ^= v[a] & v[b]
      SWAP a b → 交换
      R q      → v[q] = 0
      HMR q b  → 经典 bit b := v[q]；v[q] = 0      （X 基测量后复位）
      CZ/Z/Z_POW → 不动 X 基
      CZ .. if b → 条件门：只对 b=1 的样本生效（需要按 bit 掩码）

输出：
  每个 CCX 门在「执行前」的 v[t] 是否为 0 —— 这是判断「能否换成 R」的唯一判据。

用法：
  python3 experiments/p6_sym/symbolic.py [--seg unsynthesis] [--samples 1024]
"""
from __future__ import annotations
import os, sys, re, json, argparse, random

QREF = re.compile(r'^q(\d+)$')
BREF = re.compile(r'^b(\d+)$')
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kmx', default=os.path.join(ROOT, 'experiments/p6_sym/dqi.kmx'))
    ap.add_argument('--samples', type=int, default=1024)
    ap.add_argument('--out', default=os.path.join(ROOT, 'experiments/p6_sym/defuse.jsonl'))
    a = ap.parse_args()

    N = a.samples
    ALL = (1 << N) - 1
    random.seed(20261108)
    samples = [random.randint(1, 3133452) for _ in range(N)]

    Q = 892
    # 初始化：q0..q21 = x 的位
    v = [0] * Q
    for i in range(22):
        bits = 0
        for s in range(N):
            if (samples[s] >> i) & 1:
                bits |= 1 << s
        v[i] = bits
    cbits = {}          # 经典 bit -> N-bit 掩码

    print(f"符号执行 {a.kmx}（{N} 个样本）...", flush=True)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    out = open(a.out, 'w', encoding='utf-8')
    nccx = 0
    zero_before = 0
    cond_stack = []     # 条件门：栈里存 (bit_mask) 或 None
    with open(a.kmx, 'r', encoding='utf-8', errors='replace') as f:
        for lineno, line in enumerate(f, 1):
            s = line.strip()
            if not s or s.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
                continue
            p = s.split()
            op = p[0]
            if op == 'PUSH_CONDITION':
                # PUSH_CONDITION bK / PUSH_CONDITION bK invert
                m = BREF.match(p[1]) if len(p) > 1 else None
                mask = cbits.get(m.group(1), 0) if m else ALL
                if len(p) > 2 and p[2].startswith('invert'):
                    mask = ALL ^ mask
                cond_stack.append(mask)
                continue
            if op == 'POP_CONDITION':
                if cond_stack:
                    cond_stack.pop()
                continue
            cur = cond_stack[-1] if cond_stack else None
            if op == 'X' and len(p) >= 2:
                q = QREF.match(p[1])
                if q:
                    w = int(q.group(1))
                    if cur is None:
                        v[w] ^= ALL
                    else:
                        v[w] ^= cur
            elif op == 'R' and len(p) >= 2:
                q = QREF.match(p[1])
                if q:
                    w = int(q.group(1))
                    if cur is None:
                        v[w] = 0
                    else:
                        v[w] &= ~cur & ALL
            elif op == 'HMR' and len(p) >= 2:
                q = QREF.match(p[1])
                if q:
                    w = int(q.group(1))
                    bm = BREF.match(p[2]) if len(p) > 2 else None
                    if bm:
                        # HMR 的结果是随机的：用「固定伪随机掩码」表示（X 基不依赖它，见 docs/247）
                        import random as _r
                        val = sum((_r.getrandbits(1)<<k) for k in range(0, N, 64)) & ALL
                        cbits[bm.group(1)] = val
                    if cur is None:
                        v[w] = 0
                    else:
                        v[w] &= ~cur & ALL
            elif op == 'CX' and len(p) >= 3:
                qa, qb = QREF.match(p[1]), QREF.match(p[2])
                if qa and qb:
                    A, B = int(qa.group(1)), int(qb.group(1))
                    m = ALL if cur is None else cur
                    v[B] ^= v[A] & m
            elif op == 'CCX' and len(p) >= 4:
                qa, qb, qt = QREF.match(p[1]), QREF.match(p[2]), QREF.match(p[3])
                if qa and qb and qt:
                    A, B, T = int(qa.group(1)), int(qb.group(1)), int(qt.group(1))
                    is_zero = (v[T] == 0)
                    if is_zero: zero_before += 1
                    nccx += 1
                    out.write(json.dumps({'line': lineno, 'a': A, 'b': B, 't': T,
                                          'in_cond': (cur is not None),
                                          't_is_zero_before': is_zero,
                                          't_val_ones': bin(v[T]).count('1')}) + '\n')
                    m = ALL if cur is None else cur
                    v[T] ^= (v[A] & v[B] & m)
            elif op == 'SWAP' and len(p) >= 3:
                qa, qb = QREF.match(p[1]), QREF.match(p[2])
                if qa and qb:
                    A, B = int(qa.group(1)), int(qb.group(1))
                    v[A], v[B] = v[B], v[A]
            elif op == 'CSWAP' and len(p) >= 4:
                qc, qa, qb = QREF.match(p[1]), QREF.match(p[2]), QREF.match(p[3])
                if qc and qa and qb:
                    C, A, B = int(qc.group(1)), int(qa.group(1)), int(qb.group(1))
                    m = ALL if cur is None else cur
                    cm = v[C] & m
                    diff = (v[A] ^ v[B]) & cm
                    v[A] ^= diff; v[B] ^= diff
            # CZ / Z / Z_POW / BIT_* : 不动 X 基
            if lineno % 5_000_000 == 0:
                print(f"  ... {lineno:,} 行，CCX {nccx:,}", flush=True)
    out.close()
    print(f"\n★ 完成：CCX {nccx:,} 个，其中「执行前 t 已是 0」的 {zero_before:,} 个（{zero_before/max(1,nccx)*100:.1f}%）")
    print(f"  明细 → {a.out}")
    print(f"\n⚠️ 注意：条件门（PUSH/POP_CONDITION）按『只对 bit=1 的样本生效』处理；")
    print(f"   『t 已是 0』= 在 {N} 个样本上全为 0，是强证据但不是证明（可用更多样本复核）。")


if __name__ == '__main__':
    main()
