"""用「严格判据」找可换 R 的 uncompute CCX。

判据（四条件同时满足）：
  1. 同一三元组 (a,b,t) 出现两次 i < j
  2. i 执行前 t = 0          （符号执行给出；⇒ i 是 compute）
  3. i 与 j 之间，t 未被写     （否则 j 不是 i 的逆）
  4. j 在【条件块外】         （否则换 R 会在条件=0 时也执行 —— 这是前 5 次失败的真因）
  5. j 之后 t 的下一次操作是「写」（覆盖）或不再出现
                             （R 给 0，若后续读会看到 0；原 CCX 也给 0，所以其实等价，
                              但保守起见仍要求 j 之后不「读」t）

产出：实验/p6_sym/swap_candidates.json

用法：python3 experiments/p6_sym/find_swap.py [--maxgap 400]
"""
from __future__ import annotations
import os, re, json, argparse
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
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()

    recs = []
    with open(DEF, encoding='utf-8') as f:
        for l in f:
            try:
                recs.append(json.loads(l))
            except Exception:
                pass
    print(f"符号执行记录 {len(recs):,} 条")
    pos = defaultdict(list)
    for r in recs:
        pos[(r['a'], r['b'], r['t'])].append(r)
    print(f"三元组 {len(pos):,}")

    # ---- 第一步：只靠 defuse2 找「i 前 t=0 + j 在条件块外 + 间隔小」的初选 ----
    prelim = []
    for key, v in pos.items():
        for r1, r2 in zip(v, v[1:]):
            if r2['line'] - r1['line'] > a.maxgap:
                continue
            if not r1['t_is_zero_before'] or r2['in_cond']:
                continue
            prelim.append((r1['line'], r2['line'], key))
    print(f"初选（i 前 t=0 + j 块外 + gap<={a.maxgap}）：{len(prelim):,}")
    # 按 t 分组，便于一次流式扫描
    by_t = defaultdict(list)
    for i, j, key in prelim:
        by_t[key[2]].append([i, j, key, True, True])   # [i, j, key, 中间未写, j后未读]
    print(f"涉及 {len(by_t)} 根 wire")

    # ---- 第二步：一次流式扫描 kmx，标记「中间被写」和「j 后被读」----
    CTRLW = {'CX', 'CCX', 'CCZ'}
    WRITE1 = {'X', 'R', 'HMR'}
    BOTH = {'SWAP', 'CSWAP'}
    READONLY = {'CZ', 'Z', 'Z_POW'}
    READSPAN = 3000
    with open(KMX, encoding='utf-8', errors='replace') as f:
        for lineno, line in enumerate(f, 1):
            s = line.strip()
            if not s:
                continue
            p2 = s.split()
            op = p2[0]
            if op in ('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG'):
                continue
            ws = [int(x[1:]) for x in p2[1:] if x.startswith('q')]
            if not ws:
                continue
            touched = set()
            if op in CTRLW and len(ws) >= 2:
                touched.add(ws[-1])
                for w in ws[:-1]:
                    if w in by_t: touched.add(w)   # 读
                    # 读：只影响「j 后被读」
            elif op in WRITE1:
                touched |= set(ws)
            elif op in BOTH:
                touched |= set(ws)
            elif op in READONLY:
                touched |= set(ws)
            for w in touched:
                lst = by_t.get(w)
                if not lst:
                    continue
                iswrite = (op in WRITE1) or (op in BOTH) or (op in CTRLW and len(ws) >= 2 and ws[-1] == w)
                isread = (op in READONLY) or (op in BOTH) or (op in CTRLW and len(ws) >= 2 and w in ws[:-1])
                for rec in lst:
                    i, j = rec[0], rec[1]
                    if rec[3] and i < lineno < j and iswrite:
                        rec[3] = False
                    if rec[4] and lineno > j and lineno <= j + READSPAN and isread:
                        rec[4] = False
                    elif rec[4] and lineno > j and iswrite:
                        rec[4] = False          # 先被覆盖 ⇒ 前面的读已结束
            if lineno % 10_000_000 == 0:
                print(f"  ... 扫到 {lineno:,} 行", flush=True)

    cand = []
    for w, lst in by_t.items():
        for i, j, key, ok_mid, ok_after in lst:
            if ok_mid and ok_after:
                cand.append({'compute': i, 'uncompute': j, 'a': key[0], 'b': key[1], 't': w})
    print(f"\n★ 满足全部 5 条件的候选：{len(cand)} 个")
    for c in cand[:12]:
        print(f"   i={c['compute']:>9}  j={c['uncompute']:>9}  CCX({c['a']},{c['b']},{c['t']})")
    out = os.path.join(ROOT, 'experiments/p6_sym/swap_candidates.json')
    json.dump(cand, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"\n⇒ {out}")


if __name__ == '__main__':
    main()
