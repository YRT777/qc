"""区间图配线器：量三条线——peak_live / peak_dirty / recoverable。

peak_live   = 同时持有「后续还要用」的值的线数 ⇒ 该调度下 Q 的真下界
peak_dirty  = 同时「非 |0> 且未复位」的线数 ⇒ 不插复位就复用时的 Q
recoverable = peak_dirty - peak_live ⇒ 插 HMR/R 能回收的线数上限

局限：一根线复位后重新使用时，rem 是跨代全量计数，会偏差。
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


def profile(path):
    nu = collections.Counter()
    fd = {}
    fu = {}
    for i, (u, d, r) in enumerate(scan(path)):
        for w in u:
            nu[w] += 1
            if w not in fu:
                fu[w] = i
        for w in d:
            if w not in fd:
                fd[w] = i
    wires = set(nu) | set(fd)
    inputs = {w for w in wires if w in fu and (w not in fd or fu[w] < fd[w])}
    rem = dict(nu)
    live = set(inputs)
    dirty = set(inputs)
    pl = (0, -1)
    pd = (0, -1)
    cand = []
    for i, (u, d, r) in enumerate(scan(path)):
        for w in d:
            if rem.get(w, 0) > 0:
                live.add(w)
            dirty.add(w)
        if len(live) > pl[0]:
            pl = (len(live), i)
        if len(dirty) > pd[0]:
            pd = (len(dirty), i)
            cand = sorted(dirty - live)
        for w in u:
            if w in rem:
                rem[w] -= 1
                if rem[w] == 0:
                    live.discard(w)
        for w in r:
            dirty.discard(w)
            live.discard(w)
    return dict(wires=len(wires), peak_live=pl, peak_dirty=pd,
                recoverable=pd[0] - pl[0], candidates=cand[:40])


if __name__ == '__main__':
    for p in sys.argv[1:]:
        r = profile(p)
        print('%s: wires=%d peak_live=%s peak_dirty=%s recoverable=%d 候选=%s' % (
            p.split('/')[-1], r['wires'], r['peak_live'], r['peak_dirty'],
            r['recoverable'], r['candidates'][:8]))
