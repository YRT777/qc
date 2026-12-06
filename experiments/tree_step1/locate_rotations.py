"""定位 invsqrt 的 41 个 rotation（num_z_pow level>=4）。

官方定义（verifier 源码）：
    n_rot = int(stats.num_z_pow(min_clifford_hierarchy_level=4))

方法：二分扫描，找 n_rot «增长» 的位置 → 那就是 rotation 门。
"""
import sys

KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

PATH = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_20p056_verified_source/invsqrt_20p056505_complete/invsqrt.kmx'

lines = [l.strip() for l in open(PATH, encoding='utf-8', errors='replace') if l.strip()]
hdr = 0
for i, l in enumerate(lines):
    if l.startswith('REGISTER'):
        hdr = i + 1
    elif hdr and not l.startswith('APPEND'):
        break
body = lines[hdr:]
print(f'头 {hdr} 行，body {len(body):,} op')

_cache = {}


def nrot_upto(n):
    """跑前 n 个 body op，返回 n_rot（level>=4 的 Z 幂数）。"""
    if n in _cache:
        return _cache[n]
    prog = '\n'.join(lines[:hdr] + body[:n])
    try:
        c = km.Circuit(prog)
        sim = km.Simulator(1, counting_operations=True)
        sim.clear_for_shot()
        sim.do(c)
        st = sim.operation_statistics()
        v = int(st.num_z_pow(min_clifford_hierarchy_level=4))
    except Exception:
        v = None
    _cache[n] = v
    return v


# 先确认基线
print(f'n_rot(0) = {nrot_upto(0)}')
print(f'n_rot(全量) = {nrot_upto(len(body))}')

# 二分：找所有 n_rot 增长点
def find_increases(lo, hi, base):
    """在 [lo, hi) 找 n_rot 相对 base 的增长点（返回每个增长点的最小 n）。"""
    out = []
    stack = [(lo, hi, base)]
    while stack:
        a, b, va = stack.pop()
        vb = nrot_upto(b)
        if vb is None or va is None:
            continue
        if vb == va:
            continue
        if b - a == 1:
            out.append((b, vb - va))
            continue
        mid = (a + b) // 2
        vm = nrot_upto(mid)
        # 先右后左（保持顺序不重要，最后排序）
        stack.append((a, mid, va))
        stack.append((mid, b, vm if vm is not None else va))
    return out


increases = find_increases(0, len(body), nrot_upto(0))
increases.sort()
print()
print(f'=== 找到 {len(increases)} 个增长点（共 {sum(d for _, d in increases)} 个 rotation）===')
for n, d in increases:
    print(f'  body[{n:>6}] (+{d})  →  {body[n-1] if n > 0 else "?"}')
