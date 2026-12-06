"""从官方 circuit.ops.xz 解析出展开后的 op 流（用 compact_reader.py 的常量，不猜）。

关键修正：op record 的 size 必须含 gate/operand 的 stride（每个 8 字节 × depth）。

用法：python3 parse_official.py --stats          # 只统计
     python3 parse_official.py --kmx out.kmx     # 直接生成 kmx
"""
from __future__ import annotations
import lzma, struct, sys, os, argparse, collections

REPO = os.path.expanduser('~/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo')
sys.path.insert(0, REPO)
OPS_XZ = os.path.join(REPO, 'tasks/dqi-reed-solomon/circuits/discovered/circuit.ops.xz')

from uncompute.ops import SIGNATURES, OpKind

# required operands 个数
NREQ = {int(k): len(sig.required) for k, sig in SIGNATURES.items()}
KIND = {int(v): v.name for v in OpKind}
SEG_REGS, SEG_DATA, SEG_FLAT, SEG_LOOP, SEG_END = 0x01, 0x02, 0x03, 0x04, 0xFF
NO = (1 << 64) - 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stats', action='store_true')
    ap.add_argument('--kmx', default='')
    a = ap.parse_args()

    d = lzma.open(OPS_XZ, 'rb').read()
    print('解压', len(d) / 2 ** 20, 'MB')
    assert d[:8] == b'OPSTRM01'
    pos = 8
    cnt = collections.Counter()
    total = 0
    tables = {}

    out = open(a.kmx, 'w', encoding='utf-8') if a.kmx else None
    emitted = 0

    def u8():
        nonlocal pos
        v = d[pos]; pos += 1; return v
    def u16():
        nonlocal pos
        v = struct.unpack_from('<H', d, pos)[0]; pos += 2; return v
    def u32():
        nonlocal pos
        v = struct.unpack_from('<I', d, pos)[0]; pos += 4; return v
    def u64():
        nonlocal pos
        v = struct.unpack_from('<Q', d, pos)[0]; pos += 8; return v
    def i64():
        nonlocal pos
        v = struct.unpack_from('<q', d, pos)[0]; pos += 8; return v

    def op_record(depth, lo, hi, idxprefix):
        """解析一个 op record；idxprefix 是 list（展开后的 loop index）"""
        nonlocal total, emitted
        depth = len(idxprefix)          # stride 个数 = enclosing loop 数
        kind = u8(); flags = u8()
        kname = KIND.get(kind, str(kind))
        gate = None
        if flags & 2:
            tid = u32(); off = u64()
            st = [i64() for _ in range(depth)]
            gate = (tid, off, st)
        n = NREQ.get(kind, 0)
        vals = []
        for _ in range(n):
            base = u32()
            st = [i64() for _ in range(depth)]
            w = base + sum(s * x for s, x in zip(st, idxprefix))
            vals.append(w)
        oc = None; cc = None
        if flags & 1:
            base = u32(); st = [i64() for _ in range(depth)]
            oc = base + sum(s * x for s, x in zip(st, idxprefix))
        if flags & 4:
            base = u32(); st = [i64() for _ in range(depth)]
            cc = base + sum(s * x for s, x in zip(st, idxprefix))
        # gate 判断
        if gate is not None:
            tid, off, st = gate
            bpos = off + sum(s * x for s, x in zip(st, idxprefix))
            if not tables[tid][bpos]:
                return
        total += 1
        cnt[kname] += 1
        if out is None:
            return
        # 写 kmx
        if kind == 2:                     # NEG
            return
        line = None
        if kind == 0:   line = f'X q{vals[0]}'
        elif kind == 1: line = f'Z q{vals[0]}'
        elif kind == 3: line = f'CX q{vals[0]} q{vals[1]}'
        elif kind == 4: line = f'CZ q{vals[0]} q{vals[1]}'
        elif kind == 5: line = f'SWAP q{vals[0]} q{vals[1]}'
        elif kind == 6: line = f'CCX q{vals[0]} q{vals[1]} q{vals[2]}'
        elif kind == 7: line = f'CCZ q{vals[0]} q{vals[1]} q{vals[2]}'
        elif kind == 8: line = f'R q{vals[0]}'
        elif kind == 9: line = f'HMR q{vals[0]} b{vals[1]}'
        elif kind == 11: line = f'BIT_INVERT b{vals[0]}'
        elif kind == 12: line = f'BIT_STORE0 b{vals[0]}'
        elif kind == 13: line = f'BIT_STORE1 b{vals[0]}'
        if line is None:
            return
        eff = oc if oc is not None else cc
        if eff is not None:
            line += f' if b{eff}'
        out.write(line + '\n')
        emitted += 1

    def loop_body(depth, count, ni, idxprefix):
        for i in range(ni):
            it = u8()
            if it == 0:
                for c in range(count):
                    op_record(depth, 0, 0, idxprefix + [c])
            elif it == 1:
                c2 = u64(); ni2 = u16()
                for c in range(count):
                    loop_body(depth + 1, c2, ni2, idxprefix + [c])
            else:
                raise ValueError(('item tag', it, pos))

    # 顶层 segment 序列
    while pos < len(d):
        tag = u8()
        if tag == SEG_END:
            u64(); break
        elif tag == SEG_REGS:
            n = u32()
            for _ in range(n):
                u8(); nw = u32(); pos += 4 * nw
        elif tag == SEG_DATA:
            tid = u32(); nb = u64(); nbytes = (nb + 7) // 8
            raw = d[pos:pos + nbytes]; pos += nbytes
            bits = bytearray(nbytes * 8)
            for bi in range(nb):
                bits[bi] = (raw[bi >> 3] >> (bi & 7)) & 1
            tables[tid] = bits
            print(f'  DATA tid={tid} nbits={nb:,}')
        elif tag == SEG_FLAT:
            n = u32()
            for _ in range(n):
                op_record(0, 0, 0, [])
        elif tag == SEG_LOOP:
            c = u64(); ni = u16()
            loop_body(0, c, ni, [])
        else:
            raise ValueError(('seg tag', tag, pos))

    if out: out.close()
    print(f'\n总展开 op（gate 后）= {total:,}')
    print('=== kind 分布 ===')
    for k, v in cnt.most_common():
        print(f'  {k:12s} {v:>14,}')
    tof = cnt['CCX'] + cnt['CCZ']
    print(f'\n=> toffoli = {tof:,}（认证 442,397）')
    print(f'=> clifford = {total - tof:,}（认证 124,823,679）')
    if a.kmx:
        print(f'=> 已写 {a.kmx}（{emitted:,} 行）')


if __name__ == '__main__':
    main()
