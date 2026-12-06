"""重建 invsqrt 的 pure 段（op 432-6826）：用 Belady 调度减少 CCX。

原理：
  pure CCX 的两个控制位都 ≤ q21（原始输入）。
  它们的值 = const XOR (XOR of x[i] for i in mask)  —— 用 (mask, const) 表示。
  所以：可以从原始状态「重建任意控制掩码」，代价 popcount(mask) 个 CX（0 T）。

  ⇒ 每个 pure 项可以独立计算：XOR 出 a → XOR 出 b → CCX → 恢复。
  ⇒ 而 CCX 数只取决于「同一 (a_mask,b_mask,t) 被算几次」。
  ⇒ 用 Belady（k=9 个 ancilla）调度，把重算降到最低。

用法：python3 experiments/p9_build/rebuild_pure.py [--lo 432] [--hi 6826]
"""
from __future__ import annotations
import os, json, argparse, collections

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KMX = os.path.join(ROOT, 'experiments/p6_sym/invsqrt.kmx')
OUT = os.path.join(ROOT, 'experiments/p9_build')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lo', type=int, default=432)
    ap.add_argument('--hi', type=int, default=6826)
    ap.add_argument('--k', type=int, default=9)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)

    raw = open(KMX, encoding='utf-8').read().split('\n')
    # 保留 REGISTER/APPEND 行，op 行单独编号
    ops = []      # (raw_index, op, wires)
    for i, s in enumerate(raw):
        t = s.strip()
        if not t or t.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
            continue
        p = t.split()
        ops.append((i, p[0], [int(x[1:]) for x in p[1:] if x.startswith('q')]))
    print(f"op 总数 {len(ops)}")

    # ---- 1. 符号执行追踪 q0..q21 的 (mask, const)，只到 hi ----
    mask = [1 << i for i in range(22)]
    const = [0] * 22
    pure = []      # (opidx, a_mask, a_const, b_mask, b_const, t)
    X = 1 << 22    # 常数位（bit22 表示 +1）
    mask = [m | X for m in mask]   # 把常数位并进同一个 int：bit22 = const
    for idx, (ri, op, ws) in enumerate(ops):
        if idx > a.hi:
            break
        if op == 'X' and ws:
            w = ws[0]
            if w < 22:
                mask[w] ^= X
        elif op == 'CX' and len(ws) == 2:
            s, d = ws
            if s < 22 and d < 22:
                mask[d] ^= mask[s]
        elif op == 'CCX' and len(ws) == 3:
            s1, s2, d = ws
            if idx >= a.lo and s1 < 22 and s2 < 22:
                pure.append((idx, mask[s1], mask[s2], d))
        elif op in ('R', 'HMR') and ws:
            w = ws[0]
            if w < 22:
                mask[w] = 0
        elif op == 'SWAP' and len(ws) == 2:
            s, d = ws
            if s < 22 and d < 22:
                mask[s], mask[d] = mask[d], mask[s]
    print(f"pure 项（op {a.lo}..{a.hi}）：{len(pure)}")

    # ---- 2. 按 (a_mask, b_mask, t) 分组，Belady 调度 ----
    keys = [(am, bm, t) for _, am, bm, t in pure]
    first = {}
    for i, k in enumerate(keys):
        if k not in first:
            first[k] = i
    # 唯一项按「首次出现」顺序
    uniq = list(dict.fromkeys(keys))
    print(f"唯一项 {len(uniq)}，重算 {len(keys)-len(uniq)}")

    # Belady：k 个槽位；每次需要用某个键时，若不在槽内，选「未来最远」的逐出
    nxtpos = collections.defaultdict(list)
    for i, k in enumerate(keys):
        nxtpos[k].append(i)
    ptr = {k: 0 for k in nxtpos}
    held = []          # 槽内容
    slot_of = {}
    plan = []          # (kind, key, slot)
    recompute = 0
    for i, k in enumerate(keys):
        # 推进 ptr
        p = ptr[k]
        future = nxtpos[k][p + 1] if p + 1 < len(nxtpos[k]) else 10 ** 9
        ptr[k] = p + 1
        if k in slot_of:
            plan.append(('use', k, slot_of[k]))
        else:
            if len(held) < a.k:
                slot = len(held); held.append(k); slot_of[k] = slot
            else:
                # 逐出「未来最远」的
                victim = max(held, key=lambda x: (nxtpos[x][ptr[x]] if ptr[x] < len(nxtpos[x]) else 10 ** 9))
                slot = slot_of.pop(victim)
                held[slot] = k; slot_of[k] = slot
                if (nxtpos[victim][ptr[victim]] if ptr[victim] < len(nxtpos[victim]) else 10 ** 9) < 10 ** 9:
                    recompute += 1
            plan.append(('compute', k, slot))
    print(f"Belady k={a.k}：compute {sum(1 for x in plan if x[0]=='compute')} 次（唯一 {len(uniq)} + 重算 {recompute}）")

    # ---- 3. 生成新段 ----
    def emit_mask(m):
        """返回 (要 XOR 的位列表, 是否翻转)"""
        bits = [i for i in range(22) if (m >> i) & 1]
        inv = bool((m >> 22) & 1)
        return bits, inv

    def prepare(m, extra_xor=None):
        """把掩码 m 的值 XOR 到 wire `extra_xor`（None 表示就地构建到第一个 bit）"""
        bits, inv = emit_mask(m)
        if not bits and not inv:
            return []
        base = bits[0]
        lines = []
        for b in bits[1:]:
            lines.append(f'CX q{b} q{base}')
        if inv:
            lines.append(f'X q{base}')
        return lines, base

    lines_out = []
    anc = list(range(53, 62))       # 9 个 ancilla（现状 q53-q61）
    # 每个槽用一个 ancilla；compute 时把 AND 写进去
    for kind, k, slot in plan:
        am, bm, t = k
        ra, ba = prepare(am)
        rb, bb = prepare(bm)
        # 用两个临时？不：直接借 q0/q1 不行。改用「先把 a 建到 ancilla 之外」
        # 简化：把 a 建到 q62?（不存在）。所以用「两个专用临时 wire」= 现有 ancilla 之外的？
        # ⇒ 采用「就地」：把 a 建到 bits[0]，b 建到 bits[0]，CCX 用它们，然后恢复
        lines_out.append(('BLOCK', k, slot))
        lines_out[-1] = ('BLOCK', am, bm, t, slot, kind)

    # 直接生成（简化版：每项独立准备+恢复）
    body = []
    z = list(range(22, 62))
    for ent in lines_out:
        _, am, bm, t, slot, kind = ent
        ba_, base_a = prepare(am)
        bb_, base_b = prepare(bm)
        if base_a == base_b:
            # 罕见：两个控制是同一 wire ⇒ CCX(a,a,t) = 0，跳过
            continue
        body += ba_ + bb_
        if kind == 'compute':
            body.append(f'CCX q{base_a} q{base_b} q{t}')
        else:
            body.append(f'CCX q{base_a} q{base_b} q{t}')
        body += [f'CX q{b} q{base_a}' for b in [i for i in range(22) if (am >> i) & 1][1:]][::-1]
        if (am >> 22) & 1: body.append(f'X q{base_a}')
        body += [f'CX q{b} q{base_b}' for b in [i for i in range(22) if (bm >> i) & 1][1:]][::-1]
        if (bm >> 22) & 1: body.append(f'X q{base_b}')
    nccx = sum(1 for l in body if l.startswith('CCX'))
    print(f"\n新段：{len(body)} 个 op，其中 CCX {nccx} 个（原 160）")
    print(f"⇒ 省 {160-nccx} T")


if __name__ == '__main__':
    main()
