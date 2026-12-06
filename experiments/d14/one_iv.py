"""单区间最小步进：一次只改一个区间的槽位，看哪类区间一改就崩。

用途：把 v3/v4 的整体失败分解成「哪一类区间不能搬」。
顺序：区间按长度从短到长试，第一类崩掉的长度就是语义边界。
"""
import sys, re, collections

sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src')
from symexec import load_kmx_ops

QRE = re.compile(r'^q(\d+)$')
WRITE = {'X': [0], 'CX': [1], 'CCX': [2], 'R': [0], 'HMR': [0]}
BOTH = {'CSWAP': [1, 2], 'SWAP': [0, 1]}


def load(path='/tmp/q_v28.kmx'):
    head, raw = load_kmx_ops(path)
    parsed = []
    for l in raw:
        t = l.split()
        qidx = [k for k, x in enumerate(t) if QRE.match(x)]
        ws = [int(QRE.match(t[k]).group(1)) for k in qidx]
        parsed.append((t[0], qidx, ws, t))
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
    iv = collections.defaultdict(list)
    for w, e in ev.items():
        widx = [j for j, (p, k) in enumerate(e) if k == 'W']
        for a, ii in enumerate(widx):
            end = widx[a + 1] if a + 1 < len(widx) else len(e)
            lastR = None
            for k in range(ii + 1, end):
                if e[k][1] == 'R':
                    lastR = e[k][0]
            if lastR is not None:
                iv[w].append((e[ii][0], lastR))
    return head, parsed, iv


def move_one(head, parsed, wire, s, e, slot, out_path):
    out = []
    for i, (op, qidx, ws, t) in enumerate(parsed):
        nt = list(t)
        if s <= i <= e:
            for j, w in enumerate(ws):
                if w == wire:
                    nt[qidx[j]] = f'q{slot}'
        out.append(' '.join(nt))
    open(out_path, 'w', encoding='utf-8').write('\n'.join(head + out) + '\n')


if __name__ == '__main__':
    head, parsed, iv = load()
    # 找所有「短区间」候选：working wire 的区间，长度从小到大
    cand = []
    for w, lst in iv.items():
        if w < 22:
            continue
        for (s, e) in lst:
            cand.append((e - s, w, s, e))
    cand.sort()
    print(f"working wire 区间数 = {len(cand)}；最短 {cand[0][0]}，最长 {cand[-1][0]}")
    # 打印最短 5 个
    for L, w, s, e in cand[:5]:
        print(f"   len={L:>5}  wire q{w}  [{s},{e}]")
    print("最长 5 个：")
    for L, w, s, e in cand[-5:]:
        print(f"   len={L:>5}  wire q{w}  [{s},{e}]")
