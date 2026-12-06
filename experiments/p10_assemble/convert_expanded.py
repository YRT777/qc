"""用官方 iter_expanded() 转 kmx（不再手工展开 _items）。

这是正确路径：b.iter_expanded() 是 Builder 自己实现的「展开 + gate 跳过」，
不用我逆向 LOOP/gate 格式。

用法：python3 convert_expanded.py --out <abs.kmx>
"""
from __future__ import annotations
import sys, os, argparse

REPO = os.path.expanduser('~/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo')
sys.path.insert(0, REPO)
D = os.path.join(REPO, 'tasks/dqi-reed-solomon/circuits/discovered')
os.chdir(D); sys.path.insert(0, D)
import circuit

NO = (1 << 64) - 1
NAME = {0: 'X', 1: 'Z', 3: 'CX', 4: 'CZ', 5: 'SWAP', 6: 'CCX', 7: 'CCZ', 8: 'R', 9: 'HMR',
        11: 'BIT_INVERT', 12: 'BIT_STORE0', 13: 'BIT_STORE1'}
NEED = {0: 1, 1: 1, 3: 2, 4: 2, 5: 2, 6: 3, 7: 3, 8: 1, 9: 2, 11: 1, 12: 1, 13: 1}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    a = ap.parse_args()

    b, TOF = circuit.build()
    print('TOF =', TOF, ' peak =', b.peak_qubits)
    regs = b._registers
    nS = len(regs)
    nE = 4095
    EBASE = 1000000

    with open(a.out, 'w', encoding='utf-8') as f:
        # ---- 寄存器头 ----
        for i in range(nS):
            for w in regs[i]:
                f.write(f'APPEND_TO_REGISTER q{w} r{i}\n')
            f.write(f'REGISTER r{i} "S{i}"\n')
        for i in range(nE):
            for j in range(12):
                f.write(f'APPEND_TO_REGISTER b{EBASE + 12 * i + j} r{nS + i}\n')
            f.write(f'REGISTER r{nS + i} "E{i}"\n')

        n = 0
        w = 0
        tof = 0
        ocs = 0
        neg = 0
        bad = 0
        for op in b.iter_expanded():
            n += 1
            k = op[0]
            if k == 2:
                # NEG：全局相位翻转，kmx 支持 `NEG [if bN]`
                eff = op[5] if op[5] != NO else (op[8] if op[8] != NO else None)
                # 试：oc 极性取反（kmx 支持 `if !bN` 吗？先用 PUSH/POP 形式）
                line = 'NEG' + (f' if b{eff} invert' if eff is not None else '')
                f.write(line + '\n')
                neg += 1
                continue
            if k not in NAME:
                continue
            kk = NEED[k]
            # 9-tuple: kind, qa, qb, qt, ot, oc, rt, ct, cc
            if k == 0:   ws = [op[3]]
            elif k == 1: ws = [op[3]]
            elif k == 3: ws = [op[2], op[3]]
            elif k == 4: ws = [op[2], op[3]]
            elif k == 5: ws = [op[2], op[3]]
            elif k == 6: ws = [op[1], op[2], op[3]]
            elif k == 7: ws = [op[1], op[2], op[3]]
            elif k == 8: ws = [op[3]]
            elif k == 9: ws = [op[3], op[4]]
            else:        ws = [op[7]]
            if len(ws) != kk or any(x == NO for x in ws):
                bad += 1
                continue
            nm = NAME[k]
            line = nm + ' ' + ' '.join((f'q{x}' if k not in (9, 11, 12, 13) or i == 0 else f'b{x}')
                                       for i, x in enumerate(ws))
            # 9 号 HMR: HMR q{qt} b{ot}
            if k == 9:
                line = f'HMR q{ws[0]} b{ws[1]}'
            eff = op[5] if op[5] != NO else (op[8] if op[8] != NO else None)
            if eff is not None:
                ocs += 1
                line += f' if b{eff} invert'     # 实验：所有条件取反
            f.write(line + '\n')
            w += 1
            if k in (6, 7):
                tof += 1
            if n % 10_000_000 == 0:
                print(f'  ... {n:,} op，写 {w:,} 行', flush=True)
        print(f'\n遍历 {n:,} 个 op，写 {w:,} 行')
        print(f'  toffoli = {tof:,}（认证 442,397）')
        print(f'  NEG 丢 = {neg}  带条件 = {ocs:,}  bad = {bad:,}')


if __name__ == '__main__':
    main()
