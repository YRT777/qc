"""pure 段的 Belady 统计：用掩码追踪 + 调度，算能省多少 CCX。

只统计，不生成。确认值得再生成。

用法：python3 experiments/p9_build/stat_pure.py
"""
from __future__ import annotations
import os, collections

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KMX = os.path.join(ROOT, 'experiments/p6_sym/invsqrt.kmx')


def main():
    raw = open(KMX, encoding='utf-8').read().split('\n')
    ops = []
    for i, s in enumerate(raw):
        t = s.strip()
        if not t or t.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
            continue
        p = t.split()
        ops.append((p[0], [int(x[1:]) for x in p[1:] if x.startswith('q')]))
    print(f"op 总数 {len(ops)}")

    X = 1 << 22
    mask = [(1 << i) | X for i in range(22)]   # bit22 = 常数项
    pure = []
    for idx, (op, ws) in enumerate(ops):
        if op == 'X' and ws and ws[0] < 22:
            mask[ws[0]] ^= X
        elif op == 'CX' and len(ws) == 2 and ws[0] < 22 and ws[1] < 22:
            mask[ws[1]] ^= mask[ws[0]]
        elif op == 'CCX' and len(ws) == 3 and ws[0] < 22 and ws[1] < 22:
            pure.append((idx, mask[ws[0]], mask[ws[1]], ws[2]))
        elif op in ('R', 'HMR') and ws and ws[0] < 22:
            mask[ws[0]] = 0
        elif op == 'SWAP' and len(ws) == 2 and ws[0] < 22 and ws[1] < 22:
            mask[ws[0]], mask[ws[1]] = mask[ws[1]], mask[ws[0]]

    print(f"pure 项总数 {len(pure)}")
    keys = [(am, bm, t) for _, am, bm, t in pure]
    uniq = list(dict.fromkeys(keys))
    print(f"唯一项 {len(uniq)}，重算 {len(keys)-len(uniq)}")

    # 按段统计
    segs = [(432, 6826), (9089, 10473), (22072, 23299), (32775, 35369), (36209, 36248)]
    print(f"\n{'段':>20} {'项数':>5} {'唯一':>5} {'重算':>5} {'Belady k=9':>11}")
    tot_new = 0; tot_old = 0
    for lo, hi in segs:
        sub = [k for idx, k in zip([p[0] for p in pure], keys) if lo <= idx <= hi]
        if not sub:
            continue
        u = len(set(sub))
        # Belady
        nxt = collections.defaultdict(list)
        for i, k in enumerate(sub):
            nxt[k].append(i)
        ptr = {k: 0 for k in nxt}
        held = []; slot_of = {}; comp = 0
        for i, k in enumerate(sub):
            p = ptr[k]; ptr[k] = p + 1
            if k in slot_of:
                continue
            comp += 1
            if len(held) < 9:
                slot = len(held); held.append(k); slot_of[k] = slot
            else:
                victim = max(held, key=lambda x: nxt[x][ptr[x]] if ptr[x] < len(nxt[x]) else 10**9)
                slot = slot_of.pop(victim); held[slot] = k; slot_of[k] = slot
        tot_new += comp; tot_old += len(sub)
        print(f"  [{lo:>6},{hi:>6}] {len(sub):>5} {u:>5} {len(sub)-u:>5} {comp:>11}")
    print(f"\n⇒ 这些段合计：原 {tot_old} 个 CCX → Belady {tot_new} 个（省 {tot_old-tot_new}）")
    print(f"   占全电路 1405 T 的 {(tot_old-tot_new)/1405*100:.2f}%")
    print(f"   cost 降 {(tot_old-tot_new)*0.886*62/95345.59*100:.2f}%  ⇒ 总分 +{25.15083*((1-(tot_old-tot_new)*0.886*62/95345.59)**(-1/3)-1):.3f}")


if __name__ == '__main__':
    main()
