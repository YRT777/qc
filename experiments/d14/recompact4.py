"""重分配 v4：颜色切换处插入 SWAP（免费门），保证每个值都在它该在的槽位。

v1-v3 的错：把 wire 编号改掉就以为值到了新槽位——实际没有搬运动作。
v4 的做法：维护 slot_of[wire]，每步若目标槽 != 当前槽，就发一条 SWAP 换过去。
SWAP 是 Clifford（0 T），所以 Q 降了、T 不变。
"""
import sys, re, collections, heapq

sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src')
from symexec import load_kmx_ops

QRE = re.compile(r'^q(\d+)$')
WRITE = {'X': [0], 'CX': [1], 'CCX': [2], 'R': [0], 'HMR': [0]}
BOTH = {'CSWAP': [1, 2], 'SWAP': [0, 1]}


def main(src, dst):
    head, raw = load_kmx_ops(src)
    parsed = []
    for l in raw:
        t = l.split()
        qidx = [k for k, x in enumerate(t) if QRE.match(x)]
        ws = [int(QRE.match(t[k]).group(1)) for k in qidx]
        parsed.append((t[0], qidx, ws, t))

    # ---- 事件与区间 ----
    ev = collections.defaultdict(list)
    for i, (op, qidx, ws, t) in enumerate(parsed):
        wset = WRITE.get(op) or []
        both = BOTH.get(op) or []
        for j, w in enumerate(ws):
            if j in both:
                ev[w].append((i, 'R')); ev[w].append((i, 'W'))
            elif j in wset:
                ev[w].append((i, 'W'))
            else:
                ev[w].append((i, 'R'))
    for w in range(22):
        ev[w].insert(0, (-1, 'W'))

    ivs = []
    for w, e in ev.items():
        widx = [j for j, (p, k) in enumerate(e) if k == 'W']
        for a, ii in enumerate(widx):
            end = widx[a + 1] if a + 1 < len(widx) else len(e)
            lastR = None
            for k in range(ii, end):
                if e[k][1] == 'R':
                    lastR = e[k][0]
            ivs.append((e[ii][0], lastR if lastR is not None else e[ii][0], w))

    # ---- 并查集：同一 op 读写同一 wire 的相邻区间必须同色 ----
    parent = list(range(len(ivs)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
    bywire = collections.defaultdict(list)
    for k, (s, e, w) in enumerate(ivs):
        bywire[w].append(k)
    for w, ks in bywire.items():
        ks.sort(key=lambda k: ivs[k][0])
        for a, b in zip(ks, ks[1:]):
            if ivs[a][1] >= ivs[b][0]:
                union(a, b)

    groups = collections.defaultdict(list)
    for k in range(len(ivs)):
        groups[find(k)].append(k)
    gspan = {g: (min(ivs[k][0] for k in ks), max(ivs[k][1] for k in ks))
             for g, ks in groups.items()}

    # ---- 着色：输入首末组钉死 ----
    pin = {}
    for w in range(22):
        ks = sorted(bywire[w], key=lambda k: ivs[k][0])
        if ks:
            pin[find(ks[0])] = w
            pin[find(ks[-1])] = w
    color = {}
    occ = collections.defaultdict(list)
    for g, c in pin.items():
        color[g] = c
        occ[c].append(gspan[g])
    active = []
    for g in sorted(groups, key=lambda g: gspan[g][0]):
        if g in pin:
            continue
        s, e = gspan[g]
        active = [(ae, ac) for ae, ac in active if ae >= s]
        c = 0
        while True:
            hit = any(not (pe < s or ps > e) for ps, pe in occ.get(c, ()))
            if not hit:
                hit = any(ac == c and ae >= s for ae, ac in active)
            if not hit:
                break
            c += 1
        color[g] = c
        active.append((e, c))
    C = max(color.values()) + 1

    # ---- 每 (wire, op) 的目标颜色 ----
    per = collections.defaultdict(list)
    for k, (s, e, w) in enumerate(ivs):
        per[w].append((s, e, color[find(k)]))
    for w in per:
        per[w].sort()

    IDENT = (len(sys.argv) > 3 and sys.argv[3] == 'identity')
    def target(w, i):
        if IDENT:
            return w
        for s, e, c in per[w]:
            if s <= i <= e:
                return c
        return None

    # ---- 发射：维护 slot_of / 反向表，需要时插 SWAP ----
    slot_of = {w: w for w in range(max(per) + 1)}
    wire_at = {w: w for w in range(max(per) + 1)}
    out = []
    nswap = 0
    for i, (op, qidx, ws, t) in enumerate(parsed):
        for j, w in enumerate(ws):
            c = target(w, i)
            if c is None or slot_of[w] == c:
                continue
            cur = slot_of[w]
            other = wire_at.get(c)
            # 发 SWAP(cur, c)
            out.append(f'SWAP q{cur} q{c}')
            nswap += 1
            slot_of[w] = c
            wire_at[c] = w
            if other is not None and other != w:
                wire_at[cur] = other
                slot_of[other] = cur
            else:
                wire_at.pop(cur, None)
        newt = list(t)
        for j, w in enumerate(ws):
            newt[qidx[j]] = f'q{slot_of[w]}'
        out.append(' '.join(newt))

    # ---- 收尾：把 x 搬回 0..21（SWAP 免费） ----
    for w in range(22):
        if slot_of.get(w, w) != w:
            cur = slot_of[w]
            other = wire_at.get(w)
            out.append(f'SWAP q{cur} q{w}')
            nswap += 1
            slot_of[w] = w
            wire_at[w] = w
            if other is not None and other != w:
                wire_at[cur] = other
                slot_of[other] = cur

    open(dst, 'w', encoding='utf-8').write('\n'.join(head + out) + '\n')
    print(f"Q={C}  插入 SWAP={nswap}  总 op={len(out)}")


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
