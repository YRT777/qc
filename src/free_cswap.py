"""把 CSWAP 换成「经典控制的三次 CX」——若控制位的值已在经典比特里。

判定（结构性，不靠采样）：
  对每个 CSWAP(c, a, b) 在 op i：
    找 i 之前最近一次 HMR(c → bk)。
    若在 (hmr, i) 之间 c 没被写过、bk 没被 BIT_INVERT/BIT_STORE0 改过
    ⇒ 此刻 value(c) == value(bk) ⇒ 可替换。

替换：
    CSWAP c a b
  ⇒ PUSH_CONDITION if bk
    CX a b
    CX b a
    CX a b
    POP_CONDITION

用法：python3 src/free_cswap.py <in.kmx> <out.kmx> [--dry]
"""
import re
import sys
from pathlib import Path

QRE = re.compile(r'\bq(\d+)\b')
BRE = re.compile(r'\bb(\d+)\b')
WRITE = {'X': [0], 'CX': [1], 'CCX': [2], 'R': [0], 'HMR': [0]}
BOTH = {'CSWAP': [1, 2], 'SWAP': [0, 1]}


def transform(lines):
    ops = []
    for l in lines:
        s = l.rstrip('\n')
        t = s.strip()
        if not t or t.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
            continue
        ops.append(s)

    # 每根 wire 最近一次被写的位置；每个经典比特最近一次被改的位置
    last_write = {}
    last_bit_change = {}
    # 每根 wire 最近一次 HMR(c -> bk) 的 (位置, bk)
    last_hmr = {}

    out = []
    n_free = 0
    n_total = 0
    skipped = []
    for i, s in enumerate(ops):
        t = s.split()
        op = t[0]
        q = [int(v) for v in QRE.findall(s)]
        bs = [int(v) for v in BRE.findall(s)]

        if op == 'CSWAP' and len(q) >= 3 and ' if ' not in s:
            n_total += 1
            c, a, b = q[0], q[1], q[2]
            h = last_hmr.get(c)
            ok = False
            if h is not None:
                hp, bk = h
                if last_write.get(c, -1) <= hp and last_bit_change.get(bk, -1) <= hp:
                    ok = True
            if ok:
                out.append(f'PUSH_CONDITION if b{bk}')
                out.append(f'CX q{a} q{b}')
                out.append(f'CX q{b} q{a}')
                out.append(f'CX q{a} q{b}')
                out.append('POP_CONDITION')
                # CSWAP 不改写 c/a/b 的“值”身份（a/b 交换），保守起见仍标记为写
                last_write[a] = i
                last_write[b] = i
                n_free += 1
                continue
            skipped.append(i)

        # 记录状态
        if op == 'HMR' and q and bs:
            last_hmr[q[0]] = (i, bs[0])
            last_write[q[0]] = i
            last_bit_change[bs[0]] = i
        elif op in ('BIT_INVERT', 'BIT_STORE0') and bs:
            last_bit_change[bs[0]] = i
        else:
            for j, w in enumerate(q):
                if j in (WRITE.get(op) or []) or j in (BOTH.get(op) or []):
                    last_write[w] = i
        out.append(s)

    return out, n_free, n_total, skipped


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    lines = src.read_text(encoding='utf-8').split('\n')
    header = [l for l in lines if l.strip().startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG'))]
    body = [l for l in lines if not l.strip().startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG'))]
    out, n_free, n_total, skipped = transform(body)
    print(f'CSWAP 总数 {n_total:,}，可免费化 {n_free:,}（{n_free/max(n_total,1)*100:.1f}%）')
    print(f'仍保留 {len(skipped):,} 个')
    if n_free:
        txt = '\n'.join(header) + '\n' + '\n'.join(out) + '\n'
        dst.write_text(txt, encoding='utf-8')
        print(f'已写出 {dst}')
        print(f'预估省 {n_free*3:,} Toffoli')


if __name__ == '__main__':
    main()
