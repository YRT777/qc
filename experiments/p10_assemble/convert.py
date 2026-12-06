"""把 Anthropic discovered 的 op tape 转成竞赛 kmx。

关键：
  - OpRec.operands = ((base, strides), ...)，wire = base + Σ stride[j]·idx[j]
  - gate = (table_id, offset, strides)，位索引 = offset + Σ stride[j]·idx[j]
    gate bit = 0 ⇒ 该 op 在这次展开里「不存在」（跳过，不计 T）
  - NEG（只有 1 个）跳过（kmx 无此 op；它是全局相位）
  - oc（outcome 条件）→ kmx 没有，只能丢掉；cc（bit 条件）→ PUSH_CONDITION if bN

用法：
  python3 convert.py --limit 1000     # 只转前 1000 个 op（验证格式）
  python3 convert.py                  # 全量
"""
from __future__ import annotations
import sys, os, argparse

REPO = os.path.expanduser('~/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo')
sys.path.insert(0, REPO)
D = os.path.join(REPO, 'tasks/dqi-reed-solomon/circuits/discovered')
os.chdir(D); sys.path.insert(0, D)
import circuit
from uncompute.builder import Loop
from uncompute.compact import OpRec

KIND = ['X', 'Z', 'NEG', 'CX', 'CZ', 'SWAP', 'CCX', 'CCZ', 'R', 'HMR',
        'OXOR', 'BIT_INVERT', 'BIT_STORE0', 'BIT_STORE1']
NAME = {0: 'X', 1: 'Z', 3: 'CX', 4: 'CZ', 5: 'SWAP', 6: 'CCX', 7: 'CCZ', 8: 'R', 9: 'HMR',
        11: 'BIT_INVERT', 12: 'BIT_STORE0', 13: 'BIT_STORE1'}
NO = (1 << 64) - 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0, help='只转前 N 个 op（0=全量）')
    ap.add_argument('--out', default=os.path.expanduser('~/Documents/分析/kaggle/QC/experiments/p10_assemble/dqi_anthropic.kmx'))
    a = ap.parse_args()

    b, TOF = circuit.build()
    tables = [t.bits for t in b._tables]
    out = open(a.out, 'w', encoding='utf-8')
    # ---- 寄存器声明：S0..S69（他们的 70 个）+ E0..E4094（占位，复用 S 的 wire）----
    # 重要：必须在所有 op 之前写 APPEND/REGISTER（kmx 要求）
    regs = b._registers                     # 70 个 tuple，每个 12 个 wire id
    nS = len(regs)                          # 70
    nE = 4095
    lines_hdr = []
    for i in range(nS):
        for w in regs[i]:
            lines_hdr.append(f'APPEND_TO_REGISTER q{w} r{i}')
        lines_hdr.append(f'REGISTER r{i} "S{i}"')
    EBASE = 1000000                          # E 用远离的 bit 编号，避免和 HMR 的 ot 冲突
    for i in range(nE):
        for j in range(12):
            lines_hdr.append(f'APPEND_TO_REGISTER b{EBASE + 12*i + j} r{nS+i}')
        lines_hdr.append(f'REGISTER r{nS+i} "E{i}"')
    out.write('\n'.join(lines_hdr) + '\n')
    stats = {'ops': 0, 'tof': 0, 'skipped_gate': 0, 'neg': 0, 'oc': 0, 'cc': 0}

    def wire(operand, idx):
        base, strides = operand
        w = base
        for j, s in enumerate(strides):
            w += s * idx[j]
        return w

    def gate_ok(gate, idx):
        if gate is None:
            return True
        tid, off, strides = gate
        bpos = off
        for j, s in enumerate(strides):
            bpos += s * idx[j]
        return bool(tables[tid][bpos])

    def emit(op, idx, mult=1):
        """op 是 OpRec 或 9-tuple"""
        if isinstance(op, OpRec):
            k = op.kind
            ws = [wire(o, idx) for o in op.operands]
            oc = op.oc[0] if op.oc is not None else None
            cc = op.cc[0] if op.cc is not None else None
            gate = op.gate
        else:
            k = op[0]
            ws = [op[1], op[2], op[3]][:len(op)]
            # 9-tuple: (kind, qa, qb, qt, ot, oc, rt, ct, cc)
            ws = [op[1], op[2], op[3]]
            ws = [w for w in ws if w != NO]
            oc = op[5] if op[5] != NO else None
            cc = op[8] if op[8] != NO else None
            gate = None
        if not gate_ok(gate, idx):
            stats['skipped_gate'] += mult
            return
        if k == 2:                     # NEG
            stats['neg'] += mult
            return
        if oc is not None:
            stats['oc'] += mult
            cc_eff = oc          # outcome 条件也用 bN（kmx 里共用命名空间）
        else:
            cc_eff = cc
        name = NAME.get(k)
        if name is None:
            return
        NEED = {0:1,1:1,3:2,4:2,5:2,6:3,7:3,8:1,9:2,11:1,12:1,13:1}
        if len(ws) < NEED.get(k,0):
            stats.setdefault('bad',0); stats['bad']=stats.get('bad',0)+mult
            return
        pref = ''
        if cc is not None:
            stats['cc'] += mult
            # kmx 的条件是 PUSH_CONDITION 块，这里用单行 if 的更简单写法
            pass
        if k == 0:
            line = f'X q{ws[0]}'
        elif k == 1:
            line = f'Z q{ws[0]}'
        elif k == 3:
            line = f'CX q{ws[0]} q{ws[1]}'
        elif k == 4:
            line = f'CZ q{ws[0]} q{ws[1]}'
        elif k == 5:
            line = f'SWAP q{ws[0]} q{ws[1]}'
        elif k == 6:
            line = f'CCX q{ws[0]} q{ws[1]} q{ws[2]}'
        elif k == 7:
            line = f'CCZ q{ws[0]} q{ws[1]} q{ws[2]}'
        elif k == 8:
            line = f'R q{ws[0]}'
        elif k == 9:
            line = f'HMR q{ws[0]} b{ws[1]}'
        elif k == 11:
            line = f'BIT_INVERT b{ws[0]}'
        elif k == 12:
            line = f'BIT_STORE0 b{ws[0]}'
        elif k == 13:
            line = f'BIT_STORE1 b{ws[0]}'
        else:
            return
        if cc_eff is not None:
            line += f' if b{cc_eff}'
        out.write(line + '\n')
        stats['ops'] += mult
        if k in (6, 7):
            stats['tof'] += mult

    def walk(items, idx):
        for x in items:
            if a.limit and stats['ops'] >= a.limit:
                return True
            if isinstance(x, Loop):
                for i in range(x.count):
                    if walk(x.items, idx + [i]):
                        return True
            else:
                emit(x, idx)
        return False

    walk(b._items, [])
    out.close()
    print(f"输出 {a.out}")
    print(f"  ops = {stats['ops']:,}  toffoli = {stats['tof']:,}（认证 442,397）")
    print(f"  跳过（gate=0）= {stats['skipped_gate']:,}")
    print(f"  NEG 丢 = {stats['neg']}  有 oc 的 = {stats['oc']:,}  有 cc 的 = {stats['cc']:,}")


if __name__ == '__main__':
    main()
