"""v5：删掉「死写」op（写入值从未被读 ⇒ 不可观测），消除点区间遮蔽，再全量重着色。

与 v3 的差别：
  1. 死写 op 直接删除（不再是点区间，不会遮蔽同一 op 开始的真区间）
  2. 着色时把「写」与「其后区间」绑定，读一律取覆盖它的区间
"""
import sys, re, collections

sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src')
from symexec import load_kmx_ops

QRE = re.compile(r'^q(\d+)$')
WRITE = {'X': [0], 'CX': [1], 'CCX': [2], 'R': [0], 'HMR': [0]}
BOTH = {'CSWAP': [1, 2], 'SWAP': [0, 1]}


def analyze(path):
    head, raw = load_kmx_ops(path)
    parsed = []
    for l in raw:
        t = l.split()
        qidx = [k for k, x in enumerate(t) if QRE.match(x)]
        ws = [int(QRE.match(t[k]).group(1)) for k in qidx]
        parsed.append((t[0], qidx, ws, t))
    return head, parsed


def main(src, dst):
    head, parsed = analyze(src)
    ev = collections.defaultdict(list)
    writes_at = collections.defaultdict(list)   # op -> [(wire, kind)]
    for i, (op, qidx, ws, t) in enumerate(parsed):
        wset = WRITE.get(op) or []
        both = BOTH.get(op) or []
        for j, w in enumerate(ws):
            if j in both:
                ev[w].append((i, 'R')); ev[w].append((i, 'W'))
                writes_at[i].append((w, 'RW'))
            elif j in wset:
                ev[w].append((i, 'W'))
                writes_at[i].append((w, 'W'))
            else:
                ev[w].append((i, 'R'))
    for w in range(22):
        ev[w].insert(0, (-1, 'W'))

    # 死写：某次写之后到下次写之间没有任何读
    dead_writes = set()
    for w, e in ev.items():
        widx = [j for j, (p, k) in enumerate(e) if k == 'W']
        for a, ii in enumerate(widx):
            end = widx[a + 1] if a + 1 < len(widx) else len(e)
            if e[ii][0] < 0:
                continue
            if not any(e[k][1] == 'R' for k in range(ii + 1, end)):
                dead_writes.add((e[ii][0], w))
    print(f"死写 (op, wire) 数 = {len(dead_writes)}")

    # 删掉「所有被写 wire 都是死写」的 op
    drop = set()
    for i, items in writes_at.items():
        if items and all((i, w) in dead_writes for w, _ in items):
            drop.add(i)
    print(f"可整条删除的 op = {len(drop)}")
    keep = [k for k in range(len(parsed)) if k not in drop]
    remap = {old: new for new, old in enumerate(keep)}
    parsed2 = [parsed[k] for k in keep]

    # 重算事件/区间（在新编号下）
    ev2 = collections.defaultdict(list)
    for i, (op, qidx, ws, t) in enumerate(parsed2):
        wset = WRITE.get(op) or []
        both = BOTH.get(op) or []
        for j, w in enumerate(ws):
            if j in both:
                ev2[w].append((i, 'R')); ev2[w].append((i, 'W'))
            elif j in wset:
                ev2[w].append((i, 'W'))
            else:
                ev2[w].append((i, 'R'))
    for w in range(22):
        ev2[w].insert(0, (-1, 'W'))
    ivs = []
    for w, e in ev2.items():
        widx = [j for j, (p, k) in enumerate(e) if k == 'W']
        for a, ii in enumerate(widx):
            end = widx[a + 1] if a + 1 < len(widx) else len(e)
            lastR = None
            for k in range(ii, end):
                if e[k][1] == 'R':
                    lastR = e[k][0]
            if lastR is not None:
                ivs.append((e[ii][0], lastR, w))

    # 着色
    pinned = {w: w for w in range(22)}
    color_of_wire_span = {}
    occ = collections.defaultdict(list)
    for s, e, w in ivs:
        if w < 22:
            occ[w].append((s, e))
    nextsw = 22
    ivcol = {}
    for s, e, w in sorted(ivs, key=lambda x: x[0]):
        if w < 22:
            ivcol[(s, e, w)] = w
            continue
        c = 0
        while c < nextsw:
            if not any(not (pe < s or ps > e) for ps, pe in occ.get(c, ())):
                # 同色不得与已分配的同色区间重叠
                if not any(k[2] != w and v == c and not (k[1] < s or k[0] > e) for k, v in ivcol.items()):
                    break
            c += 1
        ivcol[(s, e, w)] = c
        nextsw = max(nextsw, c + 1)
    C = max(ivcol.values()) + 1
    print(f"着色后 Q = {C}")

    out = []
    per = collections.defaultdict(list)
    for (s, e, w), c in ivcol.items():
        per[w].append((s, e, c))
    for w in per:
        per[w].sort()
    bad = 0
    for i, (op, qidx, ws, t) in enumerate(parsed2):
        nt = list(t)
        for j, w in enumerate(ws):
            c = None
            for s, e, cc in per.get(w, []):
                if s <= i <= e:
                    c = cc; break
            if c is None:
                bad += 1; c = w
            nt[qidx[j]] = f'q{c}'
        out.append(' '.join(nt))
    print(f"未覆盖引用 = {bad}")
    open(dst, 'w', encoding='utf-8').write('\n'.join(head + out) + '\n')


if __name__ == '__main__':
    main('/tmp/q_v28.kmx', sys.argv[1] if len(sys.argv) > 1 else '/tmp/q_v28_v5.kmx')
