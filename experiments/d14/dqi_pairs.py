"""dqi：统计「算 → 只被相位/经典使用 → 撤销」的 CCX 对（可把撤销换成 HMR，省 1 T）。"""
import re, collections, bisect

QRE = re.compile(r'\bq(\d+)\b')
WRITE = {'X': [0], 'CX': [1], 'CCX': [2], 'R': [0], 'HMR': [0]}
BOTH = {'CSWAP': [1, 2], 'SWAP': [0, 1]}

path = 'experiments/d14/dqi_v28.kmx'
writes = collections.defaultdict(list)     # wire -> [op idx] 值被改
ccx_pos = collections.defaultdict(list)    # (a,b,t) -> [op idx]
n = 0
with open(path, encoding='utf-8') as f:
    for l in f:
        s = l.strip()
        if not s or s.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
            continue
        t = s.split(); op = t[0]
        q = [int(v) for v in QRE.findall(s)]
        if q:
            wset = WRITE.get(op) or []; both = BOTH.get(op) or []
            for j, w in enumerate(q):
                if j in both or j in wset:
                    writes[w].append(n)
                elif op == 'CCX':
                    pass
            if op == 'CCX' and len(q) == 3:
                ccx_pos[(q[0], q[1], q[2])].append(n)
                writes[q[2]].append(n)
        n += 1

def touched(w, lo, hi):
    """op 在 (lo, hi) 开区间内是否改过 w 的值"""
    lst = writes.get(w, [])
    k = bisect.bisect_right(lst, lo)
    return k < len(lst) and lst[k] < hi

pairs = []
for key, pos in ccx_pos.items():
    a, b, t = key
    for x, y in zip(pos, pos[1:]):
        if not (touched(a, x, y) or touched(b, x, y) or touched(t, x, y)):
            pairs.append((x, y, key))

print(f"CCX 总数 = {sum(len(v) for v in ccx_pos.values()):,}")
print(f"不同三元组 = {len(ccx_pos):,}")
print(f"「中间无任何值改动」的 CCX 对 = {len(pairs):,}")
by_t = collections.Counter(k[2] for _, _, k in pairs)
print("\n按目标 wire 分（前 10）:")
for w, c in by_t.most_common(10):
    print(f"  q{w}: {c:,} 对 ⇒ 若全换成 HMR，可省 {c:,} T")
tot = len(pairs)
print(f"\n⇒ 若全部换成 HMR：省 {tot:,} T = 总量的 {tot/383414*100:.1f}%")
