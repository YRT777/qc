"""把 invsqrt 从 46 根 wire 重分配到 N 个槽位（不改任何门，只改 wire 编号）。

原理：活跃区间图的着色数 = 最大重叠。实测 40 < 46，说明有 6 根 slack。
"""
import sys, re, collections, heapq, bisect
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src')
from symexec import load_kmx_ops

QRE = re.compile(r'^q(\d+)$')
WRITE = {'X':[0],'CX':[1],'CCX':[2],'CSWAP':[1,2],'SWAP':[0,1],'R':[0],'HMR':[0]}

def main(src, dst, ncolors_max=None):
    head, raw = load_kmx_ops(src)
    # 拆成 token 列表，便于替换 qN
    parsed = []
    for l in raw:
        t = l.split()
        qidx = [k for k,x in enumerate(t) if QRE.match(x)]
        parsed.append((t[0], qidx, [int(QRE.match(t[k]).group(1)) for k in qidx], t))
    Q = max(w for _,_,ws,_ in parsed for w in ws) + 1
    # 事件
    ev = collections.defaultdict(list)
    BOTH = {'CSWAP':[1,2],'SWAP':[0,1]}
    for i,(op,qidx,ws,t) in enumerate(parsed):
        wset = WRITE.get(op) or []
        both = BOTH.get(op) or []
        for j,w in enumerate(ws):
            if j in both:
                ev[w].append((i,'R')); ev[w].append((i,'W'))   # 先读后写
            elif j in wset:
                ev[w].append((i,'W'))
            else:
                ev[w].append((i,'R'))
    # 输入 wire 在开头就已有值：补一个 op -1 的虚拟定义
    for w in range(22):
        ev[w].insert(0, (-1, 'W'))
    # 区间
    intervals = []
    for w,e in ev.items():
        widx = [j for j,(pos,kind) in enumerate(e) if kind=='W']
        for a,ii in enumerate(widx):
            end = widx[a+1] if a+1 < len(widx) else len(e)
            lastR = None
            for k in range(ii, end):
                if e[k][1]=='R': lastR = e[k][0]
            if lastR is not None:
                intervals.append((e[ii][0], lastR, w))
            else:
                intervals.append((e[ii][0], e[ii][0], w))   # 死写：点区间
    intervals.sort()
    # 着色（输入 wire 尽量保留原编号）
    free = set(); nxt = 0; active = []   # (end, color)
    per_wire = collections.defaultdict(list)
    for s,t,w in intervals:
        while active and active[0][0] < s:
            _,c = heapq.heappop(active); free.add(c)
        if free:
            c = min(free); free.discard(c)
        else:
            c = nxt; nxt += 1
        heapq.heappush(active, (t, c))
        per_wire[w].append((s, t, c))
    for w in per_wire: per_wire[w].sort()
    C = nxt
    print(f"原始 Q={Q}  分配后 颜色数={C}")
    # 每个 op 的映射
    out = []
    unresolved = 0
    for i,(op,qidx,ws,t) in enumerate(parsed):
        newt = list(t)
        for j,w in enumerate(ws):
            iv = per_wire.get(w, [])
            # 找覆盖 i 的区间
            c = None
            for s,e,col in iv:
                if s <= i <= e: c = col; break
            if c is None:
                # 找起点 ≥ i 的第一个区间（写操作本身）
                for s,e,col in iv:
                    if s >= i: c = col; break
            if c is None:
                c = 0; unresolved += 1
            newt[qidx[j]] = f'q{c}'
        out.append(' '.join(newt))
    print(f"无法定位的 wire 引用: {unresolved}")
    open(dst,'w',encoding='utf-8').write('\n'.join(head + out) + '\n')
    print(f"已写 {dst}")

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
