"""查三个电路里有没有「相邻同门」可直接对消的（免费省 T）。"""
import collections

CASES = [
    ('invsqrt(v30)', '/tmp/inv1550.kmx'),
    ('dqi(v28)', 'experiments/d14/dqi_v28.kmx'),
    ('chem angle_k_0', '/tmp/lk0.kmx'),
]

for name, path in CASES:
    cnt = collections.Counter()
    prev = None
    adj = 0
    n = 0
    with open(path, encoding='utf-8') as f:
        for l in f:
            s = l.strip()
            if not s or s.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
                continue
            n += 1
            cnt[s.split()[0]] += 1
            if s == prev:
                adj += 1
                prev = None          # 成对消耗
            else:
                prev = s
    tof = cnt.get('CCX', 0) + cnt.get('CCZ', 0) + cnt.get('CSWAP', 0)
    print(f'{name}: ops={n:,}  Toffoli={tof}  相邻同门对={adj}', end='')
    print(f'  ⇒ 若可省则省 {adj}' if adj else '')
