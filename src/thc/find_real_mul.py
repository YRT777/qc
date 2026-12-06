"""找真正的 GF(2^12) 乘法块：控制对覆盖 12×12 = 144 种组合。

特征：
  - 一段窗口内，CCX 的控制对 (a_i, b_j) 覆盖两组的笛卡尔积
  - 两组各 12 个比特
  - CCX 数 ≈ 144（学校）或 108（Karatsuba）
"""
import sys, io, re, collections
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km

def scan(path, win=60_000, step=20_000):
    c = km.Circuit.from_file(open(path,'rb'), format='kmb')
    buf = io.StringIO(); c.to_file(buf, format='kmx')
    lines = [l.strip() for l in buf.getvalue().split('\n')
             if l.strip() and not l.startswith(('REGISTER','APPEND'))]
    N = len(lines)
    print(f'{path.split("/")[-1]}: {N:,} ops')
    hits = []
    for lo in range(0, N - win, step):
        seg = lines[lo:lo+win]
        pairs = set()
        for l in seg:
            if l.startswith('CCX '):
                p = l.split()
                a, b = int(p[1][1:]), int(p[2][1:])
                pairs.add((a, b))
        # 找「两组 12 个比特」：控制集合的大小
        ctrls = set()
        for a,b in pairs: ctrls.add(a); ctrls.add(b)
        # 若控制集合 ≈ 24，且 pairs 数 ≈ 144，可能是乘法
        if 20 <= len(ctrls) <= 28 and 100 <= len(pairs) <= 200:
            hits.append((lo, len(pairs), len(ctrls)))
    print(f'候选窗口: {len(hits)} 个')
    for lo, np_, nc in hits[:10]:
        print(f'  @{lo:,}: {np_} 个不同控制对, {nc} 个控制比特')
    return hits

if __name__ == '__main__':
    scan('/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_1102/busya_out/dqi.kmb')
