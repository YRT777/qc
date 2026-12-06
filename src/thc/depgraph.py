"""依赖图：每个比特的值依赖哪些比特（含 SWAP/CX/CCX）。

CX a b    → dep[b] |= dep[a]           （b 新值 = b XOR a）
CCX a b c → dep[c] |= dep[a] ∪ dep[b]
SWAP a b  → dep[a], dep[b] = dep[b], dep[a]
X q       → dep[q] |= {'1'}
HMR q b   → dep[q] = {q}（重置为 |0>）；经典 b 记录 dep[q] 的旧值
"""
import sys, re, collections
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src/thc')
from flow import load_lines

def build_dep(lines, lo, hi, watch):
    dep = {q: frozenset([q]) for q in watch}
    def get(q): return dep.get(q, frozenset([q]))
    def setd(q, s): dep[q] = frozenset(s)
    for i in range(lo, hi):
        p = lines[i].split()
        op = p[0]
        if op == 'CX':
            a, b = int(p[1][1:]), int(p[2][1:])
            setd(b, get(b) | get(a))
        elif op == 'CCX':
            a, b, c = int(p[1][1:]), int(p[2][1:]), int(p[3][1:])
            setd(c, get(c) | get(a) | get(b))
        elif op == 'SWAP':
            a, b = int(p[1][1:]), int(p[2][1:])
            da, db = get(a), get(b)
            setd(a, db); setd(b, da)
        elif op == 'X':
            q = int(p[1][1:]); setd(q, get(q))   # 常数不影响依赖结构
        elif op == 'HMR':
            q = int(p[1][1:]); setd(q, frozenset([q]))
        elif op == 'CSWAP':
            a,b,c = int(p[1][1:]), int(p[2][1:]), int(p[3][1:])
            da,db,dc = get(a),get(b),get(c)
            setd(b, db | dc); setd(c, dc | db)   # 近似
    return dep

if __name__ == '__main__':
    lines = load_lines('/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_1102/busya_out/dqi.kmb')
    SITE = 56241351
    QRE = re.compile(r'\bq(\d+)\b')
    watch = set()
    for i in range(SITE, SITE+40):
        for m in QRE.findall(lines[i]): watch.add(int(m))
    watch = sorted(watch)
    dep = build_dep(lines, SITE, SITE+40, watch)
    print(f'站点 @{SITE}: watch={watch}')
    print()
    for q in sorted(dep):
        d = sorted(dep[q])
        print(f'  q{q} 依赖: {d}')
    print()
    # flag 的依赖集
    fdep = sorted(dep.get(867, frozenset()))
    print(f'flag q867 的最终依赖: {fdep}')
    print(f'  ⇒ {len(fdep)} 个比特')
