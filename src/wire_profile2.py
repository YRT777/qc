"""区间图配线器 v2：按「复位代」分段计数，修掉跨代饱和。

v1 的问题：每根线只记总使用次数，被复位后重新用时总计数到不了 0，
于是所有线永远算活着，peak_live 恒等于总线数（真电路上全是 36/36、889/889）。

v2：pass 1 按复位切代，记每代的使用次数；pass 2 用代内剩余数判断存活。
内存 O(线数 × 每线的代数)，dqi 那种 7 万 HMR 也扛得住。
"""
import collections
import re
import sys

QRE = re.compile(r'^q(\d+)$')


def parse(line):
    t = line.split()
    if not t:
        return None
    op = t[0]
    if op in ('INFO_TAG', 'PUSH_CONDITION', 'BIT_INVERT'):
        return None
    if 'if' in t:
        t = t[:t.index('if')]
    qs = [int(x[1:]) for x in t[1:] if QRE.match(x)]
    if not qs:
        return None
    if op == 'HMR':
        return (qs[:1], [], qs[:1])
    if op == 'R':
        return ([], [], qs[:1])
    if op in ('X', 'NEG'):
        return ([], qs[:1], [])
    if op in ('Z', 'Z_POW'):
        return (qs[:1], [], [])
    if op == 'CX':
        return ([qs[0]], [qs[1]], [])
    if op == 'CCX':
        return (qs[:2], [qs[2]], [])
    if op in ('CZ', 'CCZ'):
        return (qs, [], [])
    if op == 'SWAP':
        return (qs, qs, [])
    if op == 'CSWAP':
        return (qs, qs[1:], [])
    return (qs, [], [])


def scan(path):
    with open(path, errors='replace') as f:
        for line in f:
            p = parse(line)
            if p:
                yield p


def build_generations(path):
    """pass 1：每根线切成若干代，记每代的使用次数。"""
    gens = collections.defaultdict(list)      # wire -> [count_gen0, count_gen1, ...]
    first_is_use = {}
    for idx, (u, d, r) in enumerate(scan(path)):
        for w in d:
            first_is_use.setdefault(w, False)
        for w in u:                               # 先记本代的读（HMR 的读属于当代）
            if w not in gens:
                gens[w] = [0]
            if w not in first_is_use:
                first_is_use[w] = True            # 先被读、从未定义过 ⇒ 输入线
            gens[w][-1] += 1
        for w in r:                               # 后开新代（HMR 的复位属于下一代）
            gens[w].append(0)
            first_is_use.setdefault(w, False)
    return gens, first_is_use


def profile(path, verbose=False):
    gens, first_is_use = build_generations(path)
    ptr = collections.defaultdict(int)         # wire -> 当前代数
    left = {w: list(g) for w, g in gens.items()}
    live = {w for w, is_in in first_is_use.items() if is_in}
    dirty = set(live)
    pl = (0, -1)
    pd = (0, -1)
    maxgap = (0, -1)
    cand = []
    for i, (u, d, r) in enumerate(scan(path)):
        for w in d:
            if left.get(w):
                k = ptr[w]
                if k < len(left[w]) and left[w][k] > 0:
                    live.add(w)
            dirty.add(w)
        if len(live) > pl[0]:
            pl = (len(live), i)
        if len(dirty) > pd[0]:
            pd = (len(dirty), i)
        gap = dirty - live                       # 同一时刻：脏但已死 ⇒ 可直接回收
        if len(gap) > maxgap[0]:
            maxgap = (len(gap), i)
            cand = sorted(gap)
        for w in u:
            if w in left:
                k = ptr[w]
                if k < len(left[w]) and left[w][k] > 0:
                    left[w][k] -= 1
                    if left[w][k] == 0:
                        live.discard(w)
        for w in r:
            live.discard(w)
            dirty.discard(w)
            ptr[w] += 1
    return dict(wires=len(gens), peak_live=pl, peak_dirty=pd,
                recoverable=maxgap[0], recoverable_at=maxgap[1], candidates=cand[:40])


if __name__ == '__main__':
    for p in sys.argv[1:]:
        r = profile(p)
        print('%s: wires=%d peak_live=%s peak_dirty=%s recoverable=%d 候选=%s' % (
            p.split('/')[-1], r['wires'], r['peak_live'], r['peak_dirty'],
            r['recoverable'], r['candidates'][:8]))
