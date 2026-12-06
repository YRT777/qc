"""找死写（流式版）：只记每根线的上次写序号与「之后是否被读过」，内存 O(线数)。"""
import re
import sys

Q = re.compile(r'q(\d+)')
SKIP = {'INFO_TAG', 'PUSH_CONDITION', 'BIT_INVERT', 'REGISTER', 'BEGIN', 'END'}


def scan(path):
    last_w = {}          # q -> (写序号, 之后是否被读)
    dead = []
    no = 0
    for line in open(path, errors='replace'):
        t = line.split()
        if not t or t[0] in SKIP:
            continue
        no += 1
        op = t[0]
        qs = [int(Q.match(x).group(1)) for x in t[1:] if Q.match(x)]
        if not qs:
            continue

        if op == 'HMR':
            q = qs[0]
            if q in last_w and not last_w[q][1]:
                dead.append((q, last_w[q][0]))
            last_w.pop(q, None)
            continue
        if op in ('CX', 'CCX', 'X', 'NEG'):
            for q in qs[:-1]:
                if q in last_w:
                    last_w[q] = (last_w[q][0], True)
            tgt = qs[-1]
            if tgt in last_w and not last_w[tgt][1]:
                dead.append((tgt, last_w[tgt][0]))
            last_w[tgt] = (no, False)
            continue
        for q in qs:
            if q in last_w:
                last_w[q] = (last_w[q][0], True)
    for q, (wn, rd) in last_w.items():
        if not rd:
            dead.append((q, wn))
    return dead


if __name__ == '__main__':
    for p in sys.argv[1:]:
        d = scan(p)
        print('%s: 死写 %d 处' % (p.split('/')[-1], len(d)))
        for q, no in d[:8]:
            print('  第 %d 条写 q%d，之后未读' % (no, q))
