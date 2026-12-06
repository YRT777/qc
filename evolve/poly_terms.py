"""换基：每组用 y 的多项式（1..4 阶），看误差与项数。"""
import math
import numpy as np
MASK = (1 << 64) - 1
def target(x):
    if x == 0: return 0.0
    r = math.isqrt((1 << 130) // x)
    return (((r + 1) >> 1) & MASK) / 2.0**64

print(f'{"阶数":>4} {"最差误差":>12} {"超容差组":>8} {"额外 CCX/组":>11} {"估算 cost":>10}')
for d in (1, 2, 3, 4, 5):
    worst = 0.0; bad = 0
    for r0 in range(16):
        Y = np.array([target((y << 4) | r0) for y in range(16)])
        yv = np.arange(16, dtype=float)
        V = np.vander(yv, d + 1)
        c, *_ = np.linalg.lstsq(V, Y, rcond=None)
        e = float(np.max(np.abs(V @ c - Y)))
        worst = max(worst, e)
        if e > 1e-6: bad += 1
    # 额外 CCX 估算：y^2 需 3 个 2 位 AND，y^3 再加 3
    extra = {1: 0, 2: 3, 3: 6, 4: 9, 5: 12}[d]
    ccx = 16 * (10 + extra + d)          # 路由 + 幂 + 每项 1 门控
    zp = 16 * (1 + d)
    print(f'{d:4d} {worst:12.2e} {bad:8d} {extra:11d} {12*(ccx+5.3*zp):10,.0f}')
