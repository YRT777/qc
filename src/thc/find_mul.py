"""找「乘法块」：连续 144 个 CCX（学校算法）或 108 个（Karatsuba）。"""
import sys, io, collections
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km

def find_ccx_blocks(path, lo, hi, target=144, gap=200):
    c = km.Circuit.from_file(open(path,'rb'), format='kmb')
    buf = io.StringIO(); c.to_file(buf, format='kmx')
    lines = [l.strip() for l in buf.getvalue().split('\n')
             if l.strip() and not l.startswith(('REGISTER','APPEND'))]
    # 在 [lo,hi) 里找连续 CCX（中间非 CCX <= gap）
    pos = [i for i in range(lo, min(hi,len(lines))) if lines[i].startswith('CCX ')]
    print(f'窗口 [{lo:,}, {hi:,}): {len(pos):,} 个 CCX')
    if not pos: return []
    blocks=[]; cur=[pos[0]]
    for p in pos[1:]:
        if p-cur[-1] <= gap: cur.append(p)
        else: blocks.append(cur); cur=[p]
    blocks.append(cur)
    sizes = collections.Counter(len(b) for b in blocks)
    print(f'  连续块（gap<={gap}）: {len(blocks)} 个')
    print(f'  大小分布（top 10）: {sizes.most_common(10)}')
    # 找「接近 144」的
    near = [b for b in blocks if 130 <= len(b) <= 160]
    print(f'  接近 144 的块: {len(near)} 个')
    if near:
        b = near[0]
        print(f'  第一个: ops {b[0]:,}..{b[-1]:,}，{len(b)} 个 CCX')
        tg = collections.Counter(lines[p].split()[3] for p in b)
        ct = collections.Counter()
        for p in b: ct[lines[p].split()[1]] += 1; ct[lines[p].split()[2]] += 1
        print(f'    目标 top5: {tg.most_common(5)}')
        print(f'    控制 top5: {ct.most_common(5)}')
    return blocks

if __name__ == '__main__':
    find_ccx_blocks('/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_1102/busya_out/dqi.kmb',
                    44_000_000, 44_500_000, gap=300)
