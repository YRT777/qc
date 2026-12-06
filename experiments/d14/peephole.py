"""peephole 对消：若两条完全相同的自逆门之间，没有任何门碰它们的公共 qubit，则两条都可删。

自逆门：X, CX, CCX, CCZ, CZ, SWAP, CSWAP（CSWAP 自逆）。
输出：可删的对数，以及其中有多少是 Toffoli。
"""
import sys
import collections

SELF_INV = {'X', 'CX', 'CCX', 'CCZ', 'CZ', 'SWAP', 'CSWAP'}
TOF = {'CCX', 'CCZ', 'CSWAP'}


def run(path, limit=None):
    ops = []          # (text, [qubits])
    with open(path, encoding='utf-8') as f:
        for l in f:
            s = l.strip()
            if not s or s.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
                continue
            t = s.split()
            op = t[0]
            qs = [x for x in t[1:] if x.startswith('q')]
            qs = [int(x[1:]) for x in qs]
            ops.append((s, op, tuple(qs)))
            if limit and len(ops) >= limit:
                break

    n = len(ops)
    dead = bytearray(n)
    # 每根 wire 的门索引栈
    stacks = collections.defaultdict(list)
    pairs = 0
    tof_pairs = 0
    for i, (text, op, qs) in enumerate(ops):
        if op in SELF_INV and qs:
            cand = None
            ok = True
            for q in qs:
                st = stacks[q]
                if not st:
                    ok = False
                    break
                if cand is None:
                    cand = st[-1]
                elif st[-1] != cand:
                    ok = False
                    break
            if ok and cand is not None and ops[cand][0] == text and not dead[cand]:
                dead[cand] = 1
                dead[i] = 1
                pairs += 1
                if op in TOF:
                    tof_pairs += 1
                for q in qs:
                    stacks[q].pop()
                continue
        for q in qs:
            stacks[q].append(i)

    tof_total = sum(1 for _, op, _ in ops if op in TOF)
    print(f'{path}')
    print(f'  ops={n:,}  Toffoli={tof_total:,}')
    print(f'  可对消的对数 = {pairs:,}（其中 Toffoli 对 = {tof_pairs:,}）')
    print(f'  ⇒ 删后 Toffoli = {tof_total - tof_pairs:,}（省 {tof_pairs} 个，{tof_pairs/max(1,tof_total)*100:.2f}%）')
    return tof_pairs, tof_total


if __name__ == '__main__':
    for p in sys.argv[1:]:
        run(p)
        print()
