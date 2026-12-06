"""局部符号执行：在指定区间里，追踪每根线的「值表达式」。

简化：用「字符串表达式」表示值（如 "a^b"），只追踪区间内的比特。
目的：理解 12 个站点里，哪个是 flag（最终被写入的）、哪些是 scratch（用完回到原值）。
"""
import sys, io, re, collections
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

QRE = re.compile(r'\bq(\d+)\b')

def load_lines(path):
    c = km.Circuit.from_file(open(path, 'rb'), format='kmb')
    buf = io.StringIO(); c.to_file(buf, format='kmx')
    return [l.strip() for l in buf.getvalue().split('\n')
            if l.strip() and not l.startswith(('REGISTER', 'APPEND'))]

def sign(a):
    """简化：用 'qN' 字符串表示"""
    if a == '0': return '1'
    return f'q{a}'

def xor(e1, e2):
    if e1 == '0': return e2
    if e2 == '0': return e1
    if e1 == e2: return '0'
    parts = sorted(set(e1.split('^')) ^ set(e2.split('^')))
    return '^'.join(parts) if parts else '0'

def symbolic_run(lines, lo, hi, watch):
    """从 lo 到 hi 做符号执行，追踪 watch 里的比特。

    watch: 关心的比特集合（初始值 = 'qN'）
    """
    val = {q: f'q{q}' for q in watch}
    def get(q): return val.get(q, f'q{q}')
    def setv(q, e): val[q] = e
    changes = collections.defaultdict(list)
    for i in range(lo, hi):
        l = lines[i]
        p = l.split()
        op = p[0]
        if op == 'X':
            q = p[1][1:]; setv(int(q), xor(get(int(q)), '1'))
        elif op == 'CX':
            a, b = int(p[1][1:]), int(p[2][1:])
            newb = xor(get(b), get(a))
            setv(b, newb)
            if b in watch: changes[b].append((i, 'CX', newb))
        elif op == 'CCX':
            a, b, c = int(p[1][1:]), int(p[2][1:]), int(p[3][1:])
            prod = f'({get(a)}&{get(b)})'
            newc = xor(get(c), prod)
            setv(c, newc)
            if c in watch: changes[c].append((i, 'CCX', newc))
        elif op == 'SWAP':
            a, b = int(p[1][1:]), int(p[2][1:])
            va, vb = get(a), get(b)
            setv(a, vb); setv(b, va)
        # CZ / Z / R / HMR / BIT_STORE 等跳过（不影响 X 基值）
    return val, changes

if __name__ == '__main__':
    P = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_1102/busya_out/dqi.kmb'
    lines = load_lines(P)
    lo, hi = 56241351, 56241400
    # 关心这段里出现的所有比特
    watch = set()
    for i in range(lo, hi):
        for m in QRE.findall(lines[i]): watch.add(int(m))
    print(f'段 [{lo}, {hi})：涉及 {len(watch)} 个比特')
    print(f'  比特: {sorted(watch)}')
    val, changes = symbolic_run(lines, lo, hi, watch)
    print()
    print('=== 段末的表达式（哪些回到原值 = scratch）===')
    for q in sorted(watch):
        e = val.get(q, f'q{q}')
        back = (e == f'q{q}')
        print(f'  q{q}: {e[:70]}{"   ← 回到原值（scratch）" if back else ""}')
    print()
    print('=== 被写入的比特（可能是 flag）===')
    for q in sorted(changes):
        print(f'  q{q}: {len(changes[q])} 次写入，末值 {val.get(q,"?")[:60]}')
