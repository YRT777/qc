"""重分配（输入钉死版）：22 根输入固定占用 0..21，工作 wire 可借用「输入死掉」的槽。"""
import sys, re, collections, heapq
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src')
from symexec import load_kmx_ops

QRE = re.compile(r'^q(\d+)$')
WRITE = {'X':[0],'CX':[1],'CCX':[2],'R':[0],'HMR':[0]}
BOTH  = {'CSWAP':[1,2],'SWAP':[0,1]}

def main(src, dst):
    head, raw = load_kmx_ops(src)
    parsed = []
    for l in raw:
        t = l.split()
        qidx = [k for k,x in enumerate(t) if QRE.match(x)]
        ws = [int(QRE.match(t[k]).group(1)) for k in qidx]
        parsed.append((t[0], qidx, ws, t))
    ev = collections.defaultdict(list)
    for i,(op,qidx,ws,t) in enumerate(parsed):
        wset = WRITE.get(op) or []; both = BOTH.get(op) or []
        for j,w in enumerate(ws):
            if j in both: ev[w].append((i,'R')); ev[w].append((i,'W'))
            elif j in wset: ev[w].append((i,'W'))
            else: ev[w].append((i,'R'))
    for w in range(22): ev[w].insert(0, (-1,'W'))
    intervals = []
    for w,e in ev.items():
        widx=[j for j,(p,k) in enumerate(e) if k=='W']
        for a,ii in enumerate(widx):
            end = widx[a+1] if a+1<len(widx) else len(e)
            lastR=None
            for k in range(ii,end):
                if e[k][1]=='R': lastR=e[k][0]
            intervals.append((e[ii][0], lastR if lastR is not None else e[ii][0], w))
    # 输入钉死：先占 0..21
    active=[]; per_wire=collections.defaultdict(list)
    inp=[iv for iv in intervals if iv[2]<22]; wrk=[iv for iv in intervals if iv[2]>=22]
    for s,t,w in inp:
        per_wire[w].append((s,t,w)); heapq.heappush(active,(t,w))
    # 工作 wire 贪心：取「当刻不被占用的最小颜色」
    wrk.sort()
    nxt=22
    for s,t,w in wrk:
        while active and active[0][0] < s:
            heapq.heappop(active)
        used={c for _,c in active}
        c=None
        for cand in range(0, nxt+1):
            if cand not in used: c=cand; break
        if c is None: c=nxt; nxt+=1
        else: nxt=max(nxt,c+1)
        heapq.heappush(active,(t,c))
        per_wire[w].append((s,t,c))
    for w in per_wire: per_wire[w].sort()
    C=max([c for iv in per_wire.values() for _,_,c in iv], default=0)+1
    print(f"分配后颜色数（Q）= {C}")
    out=[]; bad=0
    for i,(op,qidx,ws,t) in enumerate(parsed):
        newt=list(t)
        for j,w in enumerate(ws):
            iv=per_wire.get(w,[]); c=None
            for s,e,col in iv:
                if s<=i<=e: c=col; break
            if c is None:
                for s,e,col in iv:
                    if s>=i: c=col; break
            if c is None: c=0; bad+=1
            newt[qidx[j]]=f'q{c}'
        out.append(' '.join(newt))
    print(f"未定位 {bad}")
    open(dst,'w',encoding='utf-8').write('\n'.join(head+out)+'\n')

if __name__=='__main__': main(sys.argv[1], sys.argv[2])
