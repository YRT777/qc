"""T 密度分析：找 T 最密集的段（T/ops 或 T/行）。"""
import sys, io, collections
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km

def analyze(path, win=2_000_000):
    c = km.Circuit.from_file(open(path,'rb'), format='kmb')
    buf = io.StringIO(); c.to_file(buf, format='kmx')
    lines = [l.strip() for l in buf.getvalue().split('\n')
             if l.strip() and not l.startswith(('REGISTER','APPEND'))]
    N = len(lines)
    T_OPS = ('CCX','CCZ','CSWAP')
    print(f'{path.split("/")[-1]}: {N:,} ops')
    print(f'{"窗口":<22} {"ops":>10} {"T":>8} {"T/万行":>10}')
    rows=[]
    for lo in range(0, N, win):
        seg = lines[lo:lo+win]
        t = sum(1 for l in seg if l.split(' ',1)[0] in T_OPS)
        rows.append((lo, len(seg), t, t/max(len(seg),1)*10000))
        print(f'[{lo:>12,}, {lo+len(seg):>12,})  {len(seg):>10,} {t:>8,} {t/max(len(seg),1)*10000:>10.1f}')
    print()
    rows.sort(key=lambda x: -x[3])
    print('T 密度最高的 5 个窗口:')
    for lo, n, t, d in rows[:5]:
        print(f'  [{lo:,}, {lo+n:,}): T={t:,}, 密度 {d:.1f}/万行')
    return rows

if __name__ == '__main__':
    analyze('/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_1102/busya_out/dqi.kmb')
