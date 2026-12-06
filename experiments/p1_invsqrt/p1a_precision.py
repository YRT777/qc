"""P1 阶段 A（修正版）：按官方架构的真实分段模型验证精度。

**上一版为什么全 FAIL 且各段数结果一样**：我在全域 x∈[1, 3.1e6] 上做「对数均匀分段 +
在 x 的线性坐标里拟合」。这样最小的一段是 [1,2]，而 1/sqrt(x) 在那里三阶导最大
（f''' = -15/8·x^{-7/2}），误差 ~5.5e-3，跟后面分多少段无关 —— 所以四行数字完全一样。

**官方（论文附录 B.1）的真实做法**：先把 x 归约成 x = 2^e·m（m ∈ [2,4)），
即「Polynomial rescaling to cover xnorm ∈ [2,4)」。指数部分靠 Clifford 免费处理，
多项式只需要覆盖一个固定的窄区间。**分段是 mantissa 上的等宽分段，不是全域对数分段。**

所以正确模型：
    x = 2^e · m,  m ∈ [1,2)      （等价到 [2,4)，只差常数）
    1/sqrt(x) = 2^{-e/2} · 1/sqrt(m)
    地址 = m 的高 b 位 → 2^b 个等宽段
    每段用 d 次多项式拟合 1/sqrt(m)

判死门槛：max 相对误差 < 2^-24 = 5.9605e-8。
"""
import numpy as np

TOL = 2.0 ** -24


def worst_rel_error(b, d, nprobe=4096):
    """在 mantissa [1,2) 上分 2^b 段、每段 d 次拟合，返回最大相对误差。"""
    nseg = 2 ** b
    h = 1.0 / nseg
    worst = 0.0
    worst_at = None
    for k in range(nseg):
        lo = 1.0 + k * h
        hi = lo + h
        c = 0.5 * (lo + hi)
        # 在 [-1,1] 的局部坐标 t 上拟合
        t = np.linspace(-1.0, 1.0, 40)
        m = c + 0.5 * h * t
        f = 1.0 / np.sqrt(m)
        V = np.vander(t, d + 1, increasing=True)
        A = V / f[:, None]          # 相对误差权重
        bvec = np.ones_like(f)
        coef, *_ = np.linalg.lstsq(A, bvec, rcond=None)
        # 稠密校验
        t2 = np.linspace(-1.0, 1.0, nprobe)
        m2 = c + 0.5 * h * t2
        approx = np.polyval(coef[::-1], t2)
        exact = 1.0 / np.sqrt(m2)
        rel = np.abs(approx / exact - 1.0)
        i = int(np.argmax(rel))
        if rel[i] > worst:
            worst = float(rel[i])
            worst_at = float(m2[i])
    return worst, worst_at


def main():
    print(f"tolerance = 2^-24 = {TOL:.6e}\n")
    print(f"{'地址位数 b':>10} {'段数':>8} {'次数 d':>6} {'max_rel_err':>14} {'vs 2^-24':>10} {'判定':>6}")
    for b in (4, 5, 6, 7, 8, 10):
        for d in (2, 3):
            w, at = worst_rel_error(b, d)
            flag = "OK" if w < TOL else "FAIL"
            print(f"{b:>10} {2**b:>8} {d:>6} {w:>14.6e} {w/TOL:>10.4f} {flag:>6}")
    print()
    print("对照：当前公开电路 = 8 地址位 + 三次插值")


if __name__ == "__main__":
    main()
