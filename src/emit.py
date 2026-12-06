"""电路 emitter —— 把「看懂」变成「改出来」。

背景（2026-11-08 复盘 doc/220）：
  别人的接力链每一棒都有 scanner / emitter / compiler，我们只有只读的分析工具
  （trace_kmb.py 只读、rewrite_search.py 只找不改）。这是「做不出来」的第一号缺口。
  而实测发现 kickmix 支持 `km.Circuit(kmx_text)`，所以 emitter 的成本极低：
  读文本 → 改行 → 重建 → 输出 kmb，全程无损（已用 v18 验证 sha 一致）。

用法：
    # 1) 往返自检（必须过，否则 emitter 有问题）
    python3 src/emit.py roundtrip <in.kmb>

    # 2) 按行区间删除（1-based，闭区间）
    python3 src/emit.py delete <in.kmb> <out.kmb> --lines 27062:27072

    # 3) 按行区间替换成给定的一段文本
    python3 src/emit.py replace <in.kmb> <out.kmb> --lines 27062:27072 --with-file patch.txt

    # 4) 找「相邻自逆 CX 对」（删掉安全，0 收益，用来验证管线）
    python3 src/emit.py scan-cx <in.kmb>

设计原则：
  - 只做「文本级行操作」，不改语义——语义由之后的官方 verifier 判。
  - 每次操作都打印 Q / 静态 toffoli-like / ops / 与输入的差，方便一眼看出改了什么。
"""
from __future__ import annotations
import sys, os, io, hashlib, argparse
import kickmix as km


def load_kmx(path: str) -> list[str]:
    """把 .kmb/.kmx 读成行列表（.kmb 先转文本，走内存流）。"""
    if path.endswith('.kmx'):
        return [l.rstrip('\n') for l in open(path, encoding='utf-8')]
    c = km.Circuit.from_file(path)
    buf = io.StringIO()
    c.to_file(buf, format='kmx')
    return buf.getvalue().split('\n')


def build_and_save(lines: list[str], out: str) -> tuple[int, int, int]:
    txt = '\n'.join(lines)
    c = km.Circuit(txt)
    c.to_file(out, format='kmb')
    st = c.operation_statistics()
    return c.num_qubits, int(st.num_toffoli_like), len(c)


def stats_of(path: str) -> tuple[int, int, int]:
    c = km.Circuit.from_file(path)
    st = c.operation_statistics()
    return c.num_qubits, int(st.num_toffoli_like), len(c)


def sha(path: str) -> str:
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def cmd_roundtrip(a):
    out = '/tmp/_emit_roundtrip.kmb'
    Q, T, n = build_and_save(load_kmx(a.input), out)
    same = sha(a.input) == sha(out)
    print(f'输入: Q={stats_of(a.input)[0]} T={stats_of(a.input)[1]} ops={stats_of(a.input)[2]}  sha={sha(a.input)[:16]}')
    print(f'重建: Q={Q} T={T} ops={n}  sha={sha(out)[:16]}')
    print('★ 无损往返:', 'PASS' if same else 'FAIL')
    return 0 if same else 1


def cmd_delete(a):
    lo, hi = (int(x) for x in a.lines.split(':'))
    lines = load_kmx(a.input)
    Q0, T0, n0 = stats_of(a.input)
    removed = lines[lo - 1:hi]
    kept = lines[:lo - 1] + lines[hi:]
    Q1, T1, n1 = build_and_save(kept, a.output)
    print(f'删除行 {lo}..{hi}（{len(removed)} 行）')
    for l in removed[:8]:
        print('   -', l)
    if len(removed) > 8:
        print(f'   ... 共 {len(removed)} 行')
    print(f'输入: Q={Q0} T={T0} ops={n0}')
    print(f'输出: Q={Q1} T={T1} ops={n1}   ΔT={T1-T0:+d} Δops={n1-n0:+d}  sha={sha(a.output)[:16]}')
    return 0


def cmd_replace(a):
    lo, hi = (int(x) for x in a.lines.split(':'))
    lines = load_kmx(a.input)
    patch = [l.rstrip('\n') for l in open(a.with_file, encoding='utf-8') if l.strip()]
    Q0, T0, n0 = stats_of(a.input)
    new = lines[:lo - 1] + patch + lines[hi:]
    Q1, T1, n1 = build_and_save(new, a.output)
    print(f'替换行 {lo}..{hi} → {len(patch)} 行')
    print(f'输入: Q={Q0} T={T0} ops={n0}')
    print(f'输出: Q={Q1} T={T1} ops={n1}   ΔT={T1-T0:+d} Δops={n1-n0:+d}')
    return 0


def cmd_scan_cx(a):
    """找「相邻/近邻的相同 CX」——CX 自逆，成对删掉不改变幺正性。"""
    lines = load_kmx(a.input)
    pos = {}
    pairs = []
    for i, l in enumerate(lines):
        s = l.strip()
        if not s.startswith('CX '):
            continue
        pos.setdefault(s, []).append(i)
    for s, ps in pos.items():
        for x, y in zip(ps, ps[1:]):
            # 两个 CX 之间不能有碰同一对 wire 的门；保守起见只报「完全相邻」
            if y - x == 1:
                pairs.append((x + 1, y + 1, s))
    print(f'完全相邻的相同 CX 对: {len(pairs)} 个（删掉安全，但 CX 计 0 T，无收益，只用来验证管线）')
    for x, y, s in pairs[:20]:
        print(f'   行 {x} / {y}: {s}')
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)

    p1 = sub.add_parser('roundtrip'); p1.add_argument('input'); p1.set_defaults(f=cmd_roundtrip)

    p2 = sub.add_parser('delete'); p2.add_argument('input'); p2.add_argument('output')
    p2.add_argument('--lines', required=True); p2.set_defaults(f=cmd_delete)

    p3 = sub.add_parser('replace'); p3.add_argument('input'); p3.add_argument('output')
    p3.add_argument('--lines', required=True); p3.add_argument('--with-file', required=True)
    p3.set_defaults(f=cmd_replace)

    p4 = sub.add_parser('scan-cx'); p4.add_argument('input'); p4.set_defaults(f=cmd_scan_cx)

    a = ap.parse_args()
    sys.exit(a.f(a))


if __name__ == '__main__':
    main()
