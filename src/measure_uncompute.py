"""量「测量式反算」的比例：某根线的 CCX 之后，是不是靠 HMR 把它清掉。

判据：对每根线，统计它被 CCX 写入的次数，以及它被 HMR 读+复位的次数。
若 HMR 数 ≈ CCX 数 ⇒ 基本全靠测量反算（×1）；若远小于 ⇒ 主要靠 CCX 反算（×2）。
"""
import collections
import re
import sys

Q = re.compile(r'q(\d+)')


def scan(path):
    last_write = {}
    ccx_on = collections.Counter()      # 线 -> 被 CCX 写入次数
    hmr_on = collections.Counter()      # 线 -> 被 HMR 复位次数
    hmr_after_ccx = 0
    for line in open(path, errors='replace'):
        t = line.split()
        if not t:
            continue
        op = t[0]
        if op == 'HMR':
            q = int(Q.match(t[1]).group(1))
            hmr_on[q] += 1
            if last_write.get(q) == 'CCX':
                hmr_after_ccx += 1
            last_write[q] = 'HMR'
            continue
        if op in ('INFO_TAG', 'PUSH_CONDITION', 'BIT_INVERT'):
            continue
        qs = [int(Q.match(x).group(1)) for x in t[1:] if Q.match(x)]
        if not qs:
            continue
        tgt = qs[-1]
        if op == 'CCX':
            ccx_on[tgt] += 1
        last_write[tgt] = op
    return ccx_on, hmr_on, hmr_after_ccx


if __name__ == '__main__':
    for p in sys.argv[1:]:
        ccx_on, hmr_on, pair = scan(p)
        tc = sum(ccx_on.values())
        th = sum(hmr_on.values())
        # 只算「被 CCX 写过的那些线」上的 HMR
        h_on_ccx_wires = sum(hmr_on.get(w, 0) for w in ccx_on)
        print('%s' % p.split('/')[-1])
        print('  CCX 写入 %d 次，HMR 复位 %d 次，其中紧跟在 CCX 之后的 %d' % (tc, th, pair))
        print('  CCX 线与 HMR 的比 = %.3f' % (h_on_ccx_wires / max(tc, 1)))
