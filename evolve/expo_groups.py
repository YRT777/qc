"""按指数分组（每组内尾数光滑），看多项式阶数需求与估算成本。"""
import math
import numpy as np
MASK = (1 << 64) - 1
def target(x):
    if x == 0: return 0.0
    r = math.isqrt((1 << 130) // x)
    return (((r + 1) >> 1) & MASK) / 2.0**64

groups = {e: list(range(1 << e, min((1 << (e+1)), 256))) for e in range(8)}
print(f'{"阶数":>4} {"最差误差":>12} {"超容差组":>8} {"估算 cost":>10}')
for d in (1, 2, 3, 4, 5, 6):
    worst = 0.0; bad = 0
    for e, xs in groups.items():
        lo = 1 << e
        yv = np.array([x / lo - 1.0 for x in xs])      # 尾数 m-1 ∈ [0,1)
        Y = np.array([target(x) for x in xs])
        V = np.vander(yv, d + 1, increasing=True)
        c, *_ = np.linalg.lstsq(V, Y, rcond=None)
        e_ = float(np.max(np.abs(V @ c - Y)))
        worst = max(worst, e_)
        if e_ > 1e-6: bad += 1
    # 每组的额外 CCX：y^2/y^3 等幂运算，按 5 位乘估 8 个 AND 每次
    extra = max(0, (d - 1)) * 8
    ccx = 8 * (12 + extra + d)       # 8 组：路由 + 幂 + 门控
    zp = 8 * (1 + d)
    print(f'{d:4d} {worst:12.2e} {bad:8d} {12*(ccx+5.3*zp):10,.0f}')
