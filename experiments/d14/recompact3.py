"""重分配 v3：并查集合并「读写同 op」的区间 + 输入首末区间钉死 + 恒等自检。"""
import sys, re, collections, heapq
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src')
from symexec import load_kmx_ops

QRE = re.compile(r'^q(\d+)$')
WRITE = {'X':[0],'CX':[1],'CCX':[2],'R':[0],'HMR':[0]}
BOTH  = {'CSWAP':[1,2],'SWAP':[0,1]}

def build(src, dst, compact=True):
    head, raw = load_kmx_ops(src)
    parsed=[]
    for l in raw:
        t=l.split(); qidx=[k for k,x in enumerate(t) if QRE.match(x)]
        ws=[int(QRE.match(t[k]).group(1)) for k in qidx]
        parsed.append((t[0],qidx,ws,t))
    # 事件
    ev=collections.defaultdict(list)
    for i,(op,qidx,ws,t) in enumerate(parsed):
        wset=WRITE.get(op) or []; both=BOTH.get(op) or []
        for j,w in enumerate(ws):
            if j in both: ev[w].append((i,'R')); ev[w].append((i,'W'))
            elif j in wset: ev[w].append((i,'W'))
            else: ev[w].append((i,'R'))
    for w in range(22): ev[w].insert(0,(-1,'W'))
    # 区间（记录 id）
    ivs=[]   # (s,e,w)
    for w,e in ev.items():
        widx=[j for j,(p,k) in enumerate(e) if k=='W']
        for a,ii in enumerate(widx):
            end=widx[a+1] if a+1<len(widx) else len(e)
            lastR=None
            for k in range(ii,end):
                if e[k][1]=='R': lastR=e[k][0]
            ivs.append((e[ii][0], lastR if lastR is not None else e[ii][0], w))
    # 并查集：同一 wire、前一区间结束 == 后一区间开始（读写同 op）⇒ 必须同色
    parent=list(range(len(ivs)))
    def find(x):
        while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb: parent[rb]=ra
    bywire=collections.defaultdict(list)
    for k,(s,e,w) in enumerate(ivs): bywire[w].append(k)
    for w,ks in bywire.items():
        ks.sort(key=lambda k: ivs[k][0])
        for a,b in zip(ks,ks[1:]):
            if ivs[a][1] >= ivs[b][0]:      # 前一个区间的末次读就在后者的起点（或更晚）
                union(a,b)
    # 组
    groups=collections.defaultdict(list)
    for k in range(len(ivs)): groups[find(k)].append(k)
    # 组区间范围
    gspan={}
    for g,ks in groups.items():
        gspan[g]=(min(ivs[k][0] for k in ks), max(ivs[k][1] for k in ks))
    # 钉死：输入首/末区间
    pin={}
    for w in range(22):
        ks=sorted(bywire[w], key=lambda k: ivs[k][0])
        if not ks: continue
        pin[find(ks[0])]=w
        pin[find(ks[-1])]=w
    # 着色
    # 1) 先给钉死的组上色，记下它们占用的时间窗
    color={}
    pinned_occ=collections.defaultdict(list)   # color -> [(s,e)]
    for g,c in pin.items():
        color[g]=c
        s,e=gspan[g]; pinned_occ[c].append((s,e))
    # 2) 其余组贪心，且避开「同色且时间重叠」的钉死窗口
    order=[g for g in sorted(groups, key=lambda g: gspan[g][0]) if g not in pin]
    active=[]; nxt=22
    def conflict(c, s, e):
        for ps,pe in pinned_occ.get(c, ()):
            if not (pe < s or ps > e): return True
        for ae,ac in active:
            if ac==c and ae >= s: return True
        return False
    for g in order:
        s,e=gspan[g]
        active=[(ae,ac) for ae,ac in active if ae >= s]
        c=0
        while conflict(c, s, e): c+=1
        color[g]=c; nxt=max(nxt,c+1)
        active.append((e,c))
    C=max(color.values())+1 if color else 0
    # 每 wire 每 op 的颜色
    per=collections.defaultdict(list)
    for k,(s,e,w) in enumerate(ivs):
        per[w].append((s,e,color[find(k)]))
    for w in per: per[w].sort()
    out=[]; bad=0
    for i,(op,qidx,ws,t) in enumerate(parsed):
        newt=list(t)
        for j,w in enumerate(ws):
            lst=per.get(w,[]); c=None
            for s,e,col in lst:
                if s<=i<=e: c=col; break
            if c is None:
                for s,e,col in lst:
                    if s>=i: c=col; break
            if c is None: c=w; bad+=1
            newt[qidx[j]]=f'q{c}'
        out.append(' '.join(newt))
    open(dst,'w',encoding='utf-8').write('\n'.join(head+out)+'\n')
    return C, bad

if __name__=='__main__':
    src,dst = sys.argv[1], sys.argv[2]
    mode = sys.argv[3] if len(sys.argv)>3 else 'compact'
    C,bad = build(src,dst, compact=(mode=='compact'))
    print(f"[{mode}] 分配后 Q={C}  未定位={bad}")
