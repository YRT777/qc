"""Step 4：跨段 CSE —— 数「不同的 AND 项（按变量集）」，看是否接近 v22 的 454。"""
import numpy as np, collections, sys
z = np.load('/Users/yurentao/Documents/分析/kaggle/QC/experiments/p7_angle/phase_v20.npz')
B = z['bits']
N, NROT = B.shape
OFF = 10
SEG = 1 << OFF

def mobius(a):
    a = np.array(a, dtype=np.uint8)
    step = 1
    while step < a.size:
        for i in range(0, a.size, step * 2):
            a[i+step:i+2*step] ^= a[i:i+step]
        step *= 2
    return a

def terms_of(anf):
    """返回「非零项」的「变量集」列表（bitmask 形式，只保留 10 位）。"""
    idx = np.flatnonzero(anf)
    return [int(i) for i in idx]

segs = [int(x) for x in (sys.argv[1].split(',') if len(sys.argv) > 1 else ['3000'])]
pool = collections.Counter()     # 项 -> 被多少 (seg,bit) 用到
per_seg = {}
for addr in segs:
    lo = addr * SEG
    if lo + SEG > N:
        print(f"段 {addr} 越界，跳过"); continue
    s = 0
    tot_terms = 0
    for rot in range(NROT):
        a = mobius(B[lo:lo+SEG, rot])
        ts = terms_of(a)
        tot_terms += len(ts)
        for t in ts: pool[t] += 1
        s += 1
    per_seg[addr] = tot_terms
    print(f"段 {addr}: {s} 个 rotation，非零项合计 {tot_terms}", flush=True)

print(f"\n=== 跨 {len(per_seg)} 段去重后 ===")
print(f"不同的 AND 项（变量集）= {len(pool)}")
by_deg = collections.Counter(bin(t).count('1') for t in pool)
print(f"按次数分布: {dict(sorted(by_deg.items()))}")
print(f"\n被最多 (seg,bit) 用到的项（前 20）：")
print(f"{'变量集':<30} {'用到次数':>8}")
for t, c in pool.most_common(20):
    vs = [i for i in range(OFF) if (t >> i) & 1]
    print(f"  {str(vs):<28} {c:>8}")
print(f"\n⇒ 单段的项数 {list(per_seg.values())}，去重后 {len(pool)}")
print(f"⇒ 若「去重后 / 单段」≈ 1.0，说明不同段用「几乎相同的项」⇒ CSE 收益大")
