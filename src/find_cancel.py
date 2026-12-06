"""找可消的 CCX 对：同一三元组 (c1,c2,t) 出现两次，且中间目标位没被别的门碰过。

这种对可以整对删掉：CCX 是自逆的，中间没干扰就相互抵消，T 减 2。
"""
import collections
import sys

path = sys.argv[1]
last = {}            # tgt -> (triple, line_no, controls)
touch = {}           # qubit -> 最后一次被任何门碰的序号
pairs = []
no = 0
for line in open(path, errors='replace'):
    t = line.split()
    if not t or t[0] in ('INFO_TAG', 'PUSH_CONDITION', 'BIT_INVERT', 'REGISTER', 'BEGIN', 'END'):
        continue
    no += 1
    if t[0] == 'CCX':
        triple = (t[1], t[2], t[3])
        tgt = t[3]
        prev = last.get(tgt)
        ok = (prev and prev[0] == triple
              and touch.get(t[1]) == prev[2] and touch.get(t[2]) == prev[2])
        if ok:
            pairs.append((prev[1], no, triple))
            last.pop(tgt, None)
            continue
        last[tgt] = (triple, no, no)
        touch[t[1]] = no
        touch[t[2]] = no
        touch[tgt] = no
    else:
        qs = [x for x in t[1:] if x.startswith('q')]
        for x in qs:
            touch[x] = no
        if qs:
            last.pop(qs[-1], None)

print('可消 CCX 对: %d 对 ⇒ 可省 %d 个 Toffoli' % (len(pairs), 2 * len(pairs)))
for p in pairs[:8]:
    print('  第 %d 与第 %d 条: %s' % (p[0], p[1], ' '.join(p[2])))
