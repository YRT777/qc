"""用事件表筛「可换 R 的 uncompute」——避免 O(行数 × 候选数)。

判据（5 条）：
  1. 三元组 (a,b,t) 相邻出现 i<j
  2. i 前 t=0（符号执行）
  3. i..j 之间 t 未被写
  4. j 在条件块外
  5. j 之后 3000 行内 t 未被「读」（或先被写覆盖）

实现：把每个候选区间变成两个事件（i 处开始，j 处结束），扫描时只维护
「该 wire 当前活跃的候选」（每根平均 1~2 个），复杂度 O(行数)。

用法：python3 experiments/p6_sym/find_swap2.py [--maxgap 400] [--span 3000]
"""
from __future__ import annotations
import os, json, argparse
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KMX = os.path.join(ROOT, 'experiments/p6_sym/dqi.kmx')
DEF = os.path.join(ROOT, 'experiments/p6_sym/defuse2.jsonl')

CTRLW = {'CX', 'CCX', 'CCZ'}
WRITE1 = {'X', 'R', 'HMR'}
BOTH = {'SWAP', 'CSWAP'}
READONLY = {'CZ', 'Z', 'Z_POW'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--maxgap', type=int, default=400)
    ap.add_argument('--span', type=int, default=3000)
    a = ap.parse_args()

    pos = defaultdict(list)
    n = 0
    with open(DEF, encoding='utf-8') as f:
        for l in f:
            try:
                r = json.loads(l)
            except Exception:
                continue
            n += 1
            pos[(r['a'], r['b'], r['t'])].append(r)
    print(f"记录 {n:,}  三元组 {len(pos):,}")

    cands = []          # 每个: dict(i,j,t,mid=True,after=True)
    for key, v in pos.items():
        for r1, r2 in zip(v, v[1:]):
            if r2['line'] - r1['line'] > a.maxgap:
                continue
            if not r1['t_is_zero_before'] or r2['in_cond']:
                continue
            cands.append({'i': r1['line'], 'j': r2['line'], 't': key[2],
                          'a': key[0], 'b': key[1], 'mid': True, 'after': True})
    print(f"初选 {len(cands):,}")

    # 事件表
    start_ev = defaultdict(list); end_ev = defaultdict(list); after_ev = defaultdict(list)
    for k, c in enumerate(cands):
        start_ev[c['i']].append(k)
        end_ev[c['j']].append(k)
        after_ev[c['j'] + a.span].append(k)
    active = defaultdict(set)      # wire -> {cand idx}（区间内，检查 mid）
    watching = defaultdict(set)    # wire -> {cand idx}（j 后 span 内，检查 after）
    print("扫描 kmx ...")
    with open(KMX, encoding='utf-8', errors='replace') as f:
        for lineno, line in enumerate(f, 1):
            # 先处理事件（行号 = 下一个 op 行）
            if lineno in start_ev:
                for k in start_ev[lineno]:
                    active[cands[k]['t']].add(k)
            if lineno in end_ev:
                for k in end_ev[lineno]:
                    active[cands[k]['t']].discard(k)
                    watching[cands[k]['t']].add(k)
            if lineno in after_ev:
                for k in after_ev[lineno]:
                    watching[cands[k]['t']].discard(k)
            s = line.strip()
            if not s:
                continue
            p = s.split()
            op = p[0]
            if op in ('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG'):
                continue
            ws = [int(x[1:]) for x in p[1:] if x.startswith('q')]
            if not ws:
                continue
            if op in CTRLW and len(ws) >= 2:
                tgt = ws[-1]; ctrls = ws[:-1]
                # 目标被写
                for k in list(active[tgt]):
                    cands[k]['mid'] = False
                for k in list(watching[tgt]):
                    watching[tgt].discard(k)            # 先被写 ⇒ 之前的读结束
                # 控制位被读
                for w in ctrls:
                    if w in watching:
                        for k in list(watching[w]):
                            cands[k]['after'] = False
            elif op in WRITE1:
                for w in ws:
                    for k in list(active[w]):
                        cands[k]['mid'] = False
                    for k in list(watching[w]):
                        watching[w].discard(k)
            elif op in BOTH:
                for w in ws:
                    for k in list(active[w]):
                        cands[k]['mid'] = False
                    for k in list(watching[w]):
                        cands[k]['after'] = False
                        watching[w].discard(k)
            elif op in READONLY:
                for w in ws:
                    if w in watching:
                        for k in list(watching[w]):
                            cands[k]['after'] = False
            if lineno % 20_000_000 == 0:
                print(f"  ... {lineno:,}", flush=True)

    ok = [c for c in cands if c['mid'] and c['after']]
    print(f"\n★ 满足全部 5 条：{len(ok):,}")
    for c in ok[:12]:
        print(f"   i={c['i']:>9}  j={c['j']:>9}  CCX({c['a']},{c['b']},{c['t']})")
    out = os.path.join(ROOT, 'experiments/p6_sym/swap_ok.json')
    json.dump(ok, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"\n⇒ {out}")


if __name__ == '__main__':
    main()
