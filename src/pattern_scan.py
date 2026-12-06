"""批量局部改写模式搜索器（第 1 版）。

设计原则（来自 docs/228）：**不做「读懂全局」，只做「局部可验证」**。
每个模式都必须：(a) 判据可自动计算 (b) 改写可自动生成 (c) 结果能过官方 verifier。

已扫过并 0 命中的（不重复）：自逆对 / 对易抵消 / 精确抵消 / 死写 / 前缀链死值 / 7 对真删真验。

本版新增的模式（都还没扫过）：
  P1  自相等控制位：CCX a a c  ≡ CX a c            → 省 1 T
  P2  常数控制位：CCX a (恒1) c ≡ CX a c
                  CCX (恒0) b c ≡ 空
                  CCZ a b (恒1) ≡ CZ a b            → 省 1 T
  P3  常数目标位：CCX a b (恒0) 且随后立刻被清 —— 已含在「死写」里，跳过
  P4  控制位冗余：CCX a b c 其中 (a,b) 与另一处相同且目标相同 —— 已扫（7 对），跳过

做法：
  「恒 0/恒 1」通过 **值分析** 判定：在无 HMR 的连续段里，用 X 基追踪跑 N 个输入，
  若某根 wire 在所有输入下都相同 ⇒ 它是这段内的常数。
  有 HMR 的段无法做值分析，只用结构判据（P1）。

用法：
  python3 src/pattern_scan.py <circuit.kmb> [--samples 400]
"""
from __future__ import annotations
import sys, io, re, random, argparse
from collections import defaultdict, Counter
import kickmix as km

QREF = re.compile(r'^q(\d+)$')
CTRL = {'CX', 'CCX', 'CCZ'}
READ = {'CZ', 'Z', 'Z_POW'}
W1 = {'X', 'R', 'HMR'}
BOTH = {'SWAP', 'CSWAP'}
SKIP = ('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')


def qnums(ps):
    return [int(QREF.match(t).group(1)) for t in ps if QREF.match(t)]


def load_ops(path):
    c = km.Circuit.from_file(path)
    buf = io.StringIO()
    c.to_file(buf, format='kmx')
    ls = [l.strip() for l in buf.getvalue().split('\n') if l.strip()]
    ops = []
    for i, l in enumerate(ls):
        if l.startswith(SKIP):
            continue
        p = l.split()
        ops.append((i, p[0], qnums(p[1:])))
    return c.num_qubits, ls, ops


def hmr_free_segments(ls, ops, minlen=2000):
    """返回最长的若干「无 HMR」连续段（按 ops 索引）。"""
    hmr = [k for k, (i, op, w) in enumerate(ops) if op == 'HMR']
    segs = []
    prev = 0
    for k in hmr:
        if k - prev >= minlen:
            segs.append((prev, k - 1))
        prev = k + 1
    if len(ops) - prev >= minlen:
        segs.append((prev, len(ops) - 1))
    segs.sort(key=lambda t: t[0] - t[1])
    return segs


def constant_wires(ops, lo, hi, Q, samples):
    """在 ops[lo..hi] 段内，跑 samples 个输入，找在所有输入下都相同的 wire。"""
    random.seed(11)
    xs = [1, 2, 3, 3133452] + [random.randint(1, 3133452) for _ in range(samples)]
    seen = [None] * Q
    for x in xs:
        v = [0] * Q
        for i in range(22):
            v[i] = (x >> i) & 1
        for k in range(lo, hi + 1):
            op, ws = ops[k][1], ops[k][2]
            if op == 'X' and ws:
                v[ws[0]] ^= 1
            elif op == 'R' and ws:
                v[ws[0]] = 0
            elif op == 'CX' and len(ws) == 2:
                v[ws[1]] ^= v[ws[0]]
            elif op == 'CCX' and len(ws) == 3:
                v[ws[2]] ^= v[ws[0]] & v[ws[1]]
            elif op == 'SWAP' and len(ws) == 2:
                v[ws[0]], v[ws[1]] = v[ws[1]], v[ws[0]]
        for w in range(Q):
            if seen[w] is None:
                seen[w] = v[w]
            elif seen[w] != v[w]:
                seen[w] = -1          # 标记为「非常数」
    return {w: v for w, v in enumerate(seen) if v in (0, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('circuit')
    ap.add_argument('--samples', type=int, default=400)
    a = ap.parse_args()

    Q, ls, ops = load_ops(a.circuit)
    tof = sum(1 for i, op, w in ops if op in ('CCX', 'CCZ', 'CSWAP'))
    print(f"电路 {a.circuit}")
    print(f"  Q={Q}  op={len(ops)}  静态 toffoli-like={tof}\n")

    findings = defaultdict(list)

    # ---------- P1：自相等控制位 ----------
    for k, (i, op, ws) in enumerate(ops):
        if op in ('CCX', 'CCZ') and len(ws) == 3 and ws[0] == ws[1]:
            findings['P1 自相等控制位'].append((i + 1, ws))
        if op == 'CSWAP' and len(ws) == 3 and ws[1] == ws[2]:
            findings['P1 自相等控制位'].append((i + 1, ws))
    print(f"P1 自相等控制位（CCX a a c ≡ CX a c）：{len(findings['P1 自相等控制位'])} 处")

    # ---------- P2：常数控制位（只在无 HMR 段内可判） ----------
    segs = hmr_free_segments(ls, ops, minlen=2000)
    print(f"\n无 HMR 段（长度 ≥2000 op）：{[(lo, hi) for lo, hi in segs]}")
    print(f"  只在段内做值分析（{a.samples} 个随机输入 + 4 个边界值）\n")
    tot_p2 = 0
    for lo, hi in segs:
        const = constant_wires(ops, lo, hi, Q, a.samples)
        if not const:
            print(f"  段 [{lo},{hi}]：无常数 wire")
            continue
        print(f"  段 [{lo},{hi}]：常数 wire {const}")
        for k in range(lo, hi + 1):
            i, op, ws = ops[k]
            if op == 'CCX' and len(ws) == 3:
                if const.get(ws[0]) == 0 or const.get(ws[1]) == 0:
                    findings['P2 常数控制位(0)'].append((i + 1, ws))
                    tot_p2 += 1
                elif const.get(ws[0]) == 1:
                    findings['P2 常数控制位(1)'].append((i + 1, ws))
                    tot_p2 += 1
                elif const.get(ws[1]) == 1:
                    findings['P2 常数控制位(1)'].append((i + 1, ws))
                    tot_p2 += 1
            elif op == 'CCZ' and len(ws) == 3 and const.get(ws[2]) == 1:
                findings['P2 常数目标位(1)'].append((i + 1, ws))
                tot_p2 += 1
    print(f"\nP2 常数控制/目标位：{tot_p2} 处")

    # ---------- P3：目标位是常数（写进去是死写） ----------
    # 已由「死写」模式覆盖；这里只报段内常数目标位
    print("\n=== 汇总 ===")
    total = 0
    for k in sorted(findings):
        v = findings[k]
        total += len(v)
        print(f"  {k}: {len(v)} 处")
        for ln, ws in v[:8]:
            print(f"      行 {ln}  wires={ws}")
    print(f"\n★ 潜在可省 toffoli: {total}（{total/tof*100:.2f}%）")
    if total == 0:
        print("  ⇒ 这三个模式也 0 命中。累计已扫 9 类模式全部 0 命中。")


if __name__ == '__main__':
    main()
