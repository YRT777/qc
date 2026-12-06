"""按 s（前导零对数）分组，只在同一 s 内做跨段 CSE。"""
import numpy as np, collections
z = np.load('/Users/yurentao/Documents/分析/kaggle/QC/experiments/p7_angle/phase_v20.npz')
B = z['bits']
N, NROT = B.shape
OFF = 10
SEG = 1 << OFF

def mobius(a):
    a = np.array(a, dtype=np.uint8); step = 1
    while step < a.size:
        for i in range(0, a.size, step*2): a[i+step:i+2*step] ^= a[i:i+step]
        step *= 2
    return a

def s_of(x):
    bl = x.bit_length()
    return max(0, ((22 - bl) // 2) * 2)

# 选 4 个「同一 s 组」的段：s=0 组是 x ∈ [2^20, 2^22) → 段 [1024, 4096)
segs_s0 = [1100, 1500, 2000, 2500, 3000]
print(f"=== s=0 组（x ≥ 2^20），段 {segs_s0} ===")
for label, segs in [('s=0', segs_s0)]:
    pool = collections.Counter(); per = {}
    for addr in segs:
        lo = addr * SEG
        if lo + SEG > N: continue
        s = s_of(lo + 1)
        tot = 0
        for rot in range(NROT):
            a = mobius(B[lo:lo+SEG, rot])
            ts = np.flatnonzero(a)
            tot += len(ts)
            for t in ts: pool[int(t)] += 1
        per[addr] = (s, tot)
    print(f"  各段: {dict(per)}")
    print(f"  去重后不同项 = {len(pool)}")
    bd = collections.Counter(bin(t).count('1') for t in pool)
    print(f"  次数分布: {dict(sorted(bd.items()))}")
    print(f"  合计原始项数 = {sum(v for _,v in per.values())}, 压缩比 = {sum(v for _,v in per.values())/max(1,len(pool)):.1f}×")
