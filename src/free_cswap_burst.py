"""把 CSWAP burst 换成「HMR + 经典条件交换 + 恢复」。

对每个 burst（连续 CSWAP 共享同一控制位 c）：
    HMR c bNEW
    PUSH_CONDITION if bNEW
      每个 CSWAP(c,a,b) → CX a b; CX b a; CX a b
      X c                       ← 恢复 c 的原值（HMR 把它清零了）
    POP_CONDITION

代价：HMR 免费、条件 CX 免费、条件 X 免费 ⇒ 3 T/个 → 0 T。

安全性：burst 内 c 不再被读（它就是控制位），恢复后 c 值与原来相同。
"""
import re
import sys
from pathlib import Path

QRE = re.compile(r'\bq(\d+)\b')
BRE = re.compile(r'\bb(\d+)\b')


def transform(src_path, dst_path, bit_base=None):
    header = []
    ops = []
    with open(src_path, encoding='utf-8') as f:
        for l in f:
            t = l.strip()
            if not t:
                continue
            if t.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
                header.append(t)
            else:
                ops.append(t)

    if bit_base is None:
        mx = 0
        for o in ops:
            for v in BRE.findall(o):
                mx = max(mx, int(v))
        bit_base = mx + 1000
        print(f'电路最大经典比特 b{mx} ⇒ 新比特从 b{bit_base} 开始')
    out = []
    n_burst = 0
    n_cswap = 0
    bit = bit_base
    i = 0
    N = len(ops)
    while i < N:
        s = ops[i]
        if s.startswith('CSWAP') and ' if ' not in s:
            q = [int(v) for v in QRE.findall(s)]
            c = q[0]
            # 收集 burst：连续 CSWAP 且控制位相同
            j = i
            burst = []
            while j < N:
                sj = ops[j]
                if not sj.startswith('CSWAP') or ' if ' in sj:
                    break
                qj = [int(v) for v in QRE.findall(sj)]
                if qj[0] != c:
                    break
                burst.append((qj[1], qj[2]))
                j += 1
            # 输出变换
            bk = bit
            bit += 1
            out.append(f'HMR q{c} b{bk}')
            out.append(f'PUSH_CONDITION if b{bk}')
            for (a, b) in burst:
                out.append(f'CX q{a} q{b}')
                out.append(f'CX q{b} q{a}')
                out.append(f'CX q{a} q{b}')
            out.append(f'X q{c}')
            out.append('POP_CONDITION')
            n_burst += 1
            n_cswap += len(burst)
            i = j
            continue
        out.append(s)
        i += 1

    with open(dst_path, 'w', encoding='utf-8') as f:
        for h in header:
            f.write(h + '\n')
        for o in out:
            f.write(o + '\n')
    return n_burst, n_cswap, bit - bit_base


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    nb, nc, nbits = transform(sys.argv[1], sys.argv[2])
    print(f'burst {nb:,} 个，替换 CSWAP {nc:,} 个，用掉经典比特 {nbits}')
    print(f'⇒ 预估省 {nc*3:,} Toffoli')
