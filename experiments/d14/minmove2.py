"""最小步进压缩 v2：victim 的「每个区间」各自找空闲输入槽（无需 SWAP）。

只搬一根 wire（默认 45，最大编号），其余 wire 全部原样。
若成功，Q 46→45，且任何失败都能立刻归因到这一根。
"""
import sys, re, collections

sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src')
from symexec import load_kmx_ops
from minmove import intervals_of, overlaps

QRE = re.compile(r'^q(\d+)$')


def build(src, dst, victim, slots=range(0, 22)):
    head, parsed, iv = intervals_of(src)
    # 其它 wire（含输入）在每根槽位上的占用区间
    occ = collections.defaultdict(list)
    for w, lst in iv.items():
        if w == victim:
            continue
        for a in lst:
            occ[w].append(a)
    assign = []          # [(interval, slot)]
    used = collections.defaultdict(list)
    for a in iv[victim]:
        pick = None
        for c in slots:
            if all(not overlaps(a, b) for b in occ[c]) and all(not overlaps(a, b) for b in used[c]):
                pick = c; break
        if pick is None:
            return None, a
        assign.append((a, pick))
        used[pick].append(a)
    # 校验：同一时刻不能有两个区间落在同一槽（已由 used 保证）
    out = []
    for op, qidx, ws, t in parsed:
        nt = list(t)
        for j, w in enumerate(ws):
            if w != victim:
                continue
            # 找出包含该 op 的区间
            sl = None
            for (s, e), c in assign:
                if s <= op <= e:
                    sl = c; break
            if sl is None:      # 该 op 是某区间的起点但被上一步漏掉
                for (s, e), c in assign:
                    if s >= op:
                        sl = c; break
            if sl is None:
                return None, ('uncovered', op)
            nt[qidx[j]] = f'q{sl}'
        out.append(' '.join(nt))
    open(dst, 'w', encoding='utf-8').write('\n'.join(head + out) + '\n')
    return assign, None


if __name__ == '__main__':
    victim = int(sys.argv[1]) if len(sys.argv) > 1 else 45
    res, err = build('/tmp/q_v28.kmx', f'/tmp/qv{victim}.kmx', victim)
    if res is None:
        print(f"wire {victim} 失败: {err}")
    else:
        print(f"wire {victim} 成功: {len(res)} 个区间，用到槽位 {sorted({c for _,c in res})}")
