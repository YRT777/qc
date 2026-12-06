"""最小步进压缩：一次只搬一根 working wire 到一个「整段都空」的输入槽。

与 v1-v4 的差别：不动任何其他 wire（其他 wire 全部保持原编号），
所以错误只可能来自这一根 wire 的搬迁，容易定位、容易回滚。
"""
import sys, re, collections

sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src')
from symexec import load_kmx_ops

QRE = re.compile(r'^q(\d+)$')
WRITE = {'X': [0], 'CX': [1], 'CCX': [2], 'R': [0], 'HMR': [0]}
BOTH = {'CSWAP': [1, 2], 'SWAP': [0, 1]}


def intervals_of(path):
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
            for k in range(ii, end):
                if e[k][1] == 'R':
                    lastR = e[k][0]
            iv[w].append((e[ii][0], lastR if lastR is not None else e[ii][0]))
    return head, parsed, iv


def overlaps(a, b):
    return not (a[1] < b[0] or b[1] < a[0])


def try_move(src, dst, victim, slot):
    """把 victim 这根 wire 的所有区间搬到 slot（0..21），其余全部不动。"""
    head, parsed, iv = intervals_of(src)
    # slot 的占用者：本来就在 slot 的那根 wire（输入线，保持钉死）
    occ = iv[slot]
    for a in iv[victim]:
        for b in occ:
            if overlaps(a, b):
                return None   # 冲突
    # 通过：改写
    out = []
    for op, qidx, ws, t in parsed:
        nt = list(t)
        for j, w in enumerate(ws):
            if w == victim:
                nt[qidx[j]] = f'q{slot}'
        out.append(' '.join(nt))
    # victim 若本来是最大编号，Q 会顺带降 1；否则需要重编号，这里先只做「victim 是最大编号」的情形
    open(dst, 'w', encoding='utf-8').write('\n'.join(head + out) + '\n')
    return True


if __name__ == '__main__':
    src = '/tmp/q_v28.kmx'
    head, parsed, iv = intervals_of(src)
    Qmax = max(w for _, _, ws, _ in parsed for w in ws)
    print(f"最大编号 {Qmax}")
    found = []
    for victim in range(22, Qmax + 1):
        for slot in range(0, 22):
            if try_move(src, f'/tmp/probe.kmx', victim, slot) is not None:
                found.append((victim, slot))
                break
    print(f"可搬到某个输入槽的 working wire: {found[:10]}  （共 {len(found)} 根）")
