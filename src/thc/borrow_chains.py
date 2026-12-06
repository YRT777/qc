"""检测「借用 in-use 线的 Toffoli 链」（HW-09 要替换的目标）。

特征：
  一段 CCX 序列，其目标比特在该段前后「有别的值」（被借用），
  段结束后用「逆序 CCX」恢复（uncompute）。
  ⇒ 表现：同一组 CCX（控制+目标相同）在附近「正序出现 + 逆序出现」。

识别：找「连续 CCX 段」，其中「前一半 = 后一半的逆序」（镜像）。
"""
import sys, io, collections
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

def load_lines(path):
    c = km.Circuit.from_file(open(path, 'rb'), format='kmb')
    buf = io.StringIO(); c.to_file(buf, format='kmx')
    return [l.strip() for l in buf.getvalue().split('\n')
            if l.strip() and not l.startswith(('REGISTER', 'APPEND'))]

def find_mirror_segments(lines, max_gap=30, min_half=3):
    """找「前一半是后一半逆序」的 CCX 段。"""
    pos = [i for i, l in enumerate(lines) if l.startswith('CCX ')]
    if not pos: return []
    runs = []; cur = [pos[0]]
    for p in pos[1:]:
        if p - cur[-1] <= max_gap: cur.append(p)
        else: runs.append(cur); cur = [p]
    runs.append(cur)
    out = []
    for r in runs:
        ops = [lines[p] for p in r]
        n = len(ops)
        # 找镜像点：前 k 个 == 后 k 个的逆序
        best = 0
        for k in range(min_half, n//2 + 1):
            if ops[:k] == ops[-k:][::-1]:
                best = k
        if best: out.append((r, best, n))
    return out

if __name__ == '__main__':
    P = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_1102/busya_out/dqi.kmb'
    lines = load_lines(P)
    print(f'{P.split("/")[-1]}: {len(lines):,} ops')
    segs = find_mirror_segments(lines)
    print(f'镜像段（CCX 正反成对）: {len(segs)} 个')
    print()
    print('%-12s %-8s %-8s %-10s' % ('起点', '总长', '镜像半长', '目标'))
    for r, k, n in segs[:15]:
        tgt = collections.Counter(lines[p].split()[3] for p in r)
        print('%-12d %-8d %-8d %-10s' % (r[0], n, k, tgt.most_common(2)))
    print()
    # 统计：镜像段的总 CCX 数（可被「测量反计算」替换的部分）
    tot = sum(n for _, _, n in segs)
    half = sum(k for _, k, _ in segs)
    print(f'镜像段覆盖 {tot:,} 个 CCX，其中「可省的 uncompute 半」= {half:,}')
    print(f'⇒ 若全部换成「测量反计算」（每 half 个省 ~half），最多省 {half:,} CCX')
