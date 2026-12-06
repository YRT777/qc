"""关键测试：1024 个 AND 项（10 变量）作为「1024 位真值表向量」的 GF(2) 秩。
如果秩 = 454，那 v22 的 454 就是「线性基」。"""
import numpy as np, collections

OFF = 10
SZ = 1 << OFF
# 每个「变量集」的「真值表」= 1024 位向量
print(f"构造 {SZ} 个「AND 项」的真值表（每个 {SZ} 位）...", flush=True)
vecs = []
for t in range(SZ):
    v = np.ones(SZ, dtype=np.uint8)
    for i in range(OFF):
        if (t >> i) & 1:
            v &= ((np.arange(SZ) >> i) & 1).astype(np.uint8)
    vecs.append(v)
print("构造完成。算 GF(2) 秩...", flush=True)

# GF(2) 秩（用 numpy packbits 加速）
packed = np.packbits(np.array(vecs, dtype=np.uint8), axis=1)  # (1024, 128)
basis = []   # 存 (pivot_bit, packed_row)
rank = 0
for i in range(SZ):
    row = packed[i].copy()
    # 消元：用「最高的非零 bit」做 pivot
    while True:
        idx = np.flatnonzero(row)
        if len(idx) == 0: break
        p = int(idx[-1]) * 8 + (7 - int((row[idx[-1]] & 0x01) and 0))  # 简化：用 byte 索引
        # 需要精确 bit 位置：找最高 bit
        b = int(row[idx[-1]])
        hi = b.bit_length() - 1
        p = int(idx[-1]) * 8 + hi
        if p in [q for q, _ in basis]:
            br = next(r for q, r in basis if q == p)
            row ^= br
        else:
            basis.append((p, row)); rank += 1
            break
print(f"\n1024 个 AND 项的 GF(2) 秩 = {rank}")
print(f"v22 的「无地址位 CCX」= 454")
print(f"⇒ {'一致！v22 的 454 就是线性基' if abs(rank-454)<=30 else '不一致（差 %d）' % (rank-454)}")

# 对照：只取「次数 ≤ 某值」的项，看哪一档的秩是 454
print(f"\n{'次数上限':>8} {'项数':>6} {'秩':>6}")
for maxdeg in range(0, 11):
    sel = [i for i in range(SZ) if bin(i).count('1') <= maxdeg]
    if not sel: continue
    pk = packed[sel]
    bs = []; r = 0
    for k in range(len(sel)):
        row = pk[k].copy()
        while True:
            idx = np.flatnonzero(row)
            if len(idx) == 0: break
            b = int(row[idx[-1]]); hi = b.bit_length()-1
            p = int(idx[-1])*8 + hi
            hit = None
            for q, rr in bs:
                if q == p: hit = rr; break
            if hit is not None: row ^= hit
            else: bs.append((p,row)); r += 1; break
    print(f"  {maxdeg:>6} {len(sel):>6} {r:>6}", flush=True)
