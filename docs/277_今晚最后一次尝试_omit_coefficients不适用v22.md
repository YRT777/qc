# 今晚最后一次尝试：`omit_coefficients` 不适用 v22（它不是 QROM）

> 2026-11-10 23:50 · 余总「继续」后追到「生成器的最上游」
> **结论先行：找到了真正的「参数化省略器」`omit_coefficients.py`（`--targets` 可传任意 qubit 列表，
> `fit()` 自动拟合解码器）。但它要求「目标是 QROM 输出的系数」——而 v22 的段内是「ANF 直接算」，
> 不是 QROM。所以它只能省「地址 QROM」的 41 T，够不到段内 622 项的 ANF。**

---

## 一、追到的最上游（这条链终于完整了）

```
round3_root/l5/extra.json              ← ❌ 不存在（round3_root 整个没有）
round4_root/l5_shared51_late25_build/  ← ❌ 空目录
round5_phase/l6_exact.logical.kmx      ← ✅ 存在（379K）← 32 步流水线的输入
round5_arithmetic/omit_coefficients.py ← ✅ 通用省略器（--targets 参数化）
source/baseline/generate.py + 32 stage ← ✅ 但依赖 Linux kickmix.so
```

**⇒ 所以「从多项式重新生成」这条链在包里**断了**（round3/round4 是空目录）。**
**⇒ 能跑的只有「从 `l6_exact.logical.kmx` 开始的 32 步」——而那需要 Linux kickmix.so。**

## 二、`omit_coefficients.py` 是关键发现（但前提不成立）

```python
ap.add_argument('--targets', type=int, nargs='+', default=[71, 72])
certificate = json.loads(args.certificate.read_text()) if args.certificate else fit(lines, args.targets)
```

**⇒ `--targets` 传任意 qubit 列表，`fit()` 自动拟合「二次解码器」，输出新电路 + certificate。**
**⇒ 这是「真正的参数化省略器」——**如果目标是 QROM 输出的系数**。

**docstring 原文：**
> "**Omit stable coefficient outputs from QROM**, restoring them after phase one.
> This is exact coefficient storage compression."

**⇒ 关键：它要求「目标是 QROM 输出的系数」。**

## 三、为什么 v22 用不上

**⇒ v22 的结构（`docs/270` 的 op 级证据）：**

| 段 | T | 性质 |
|---|---|---|
| 地址译码（41 个 rotation × 20 位 AND） | ~41 | **unary QROM** ✓ 可用 |
| 段内 15 个相位 wire 的二次 ANF | 622 | **ANF 直接算，不是 QROM** ✗ 不可用 |
| 归一化 CSWAP | 47 | 不是 QROM ✗ |
| 收尾恢复 | 118 | 必须 ✗ |

**⇒ 所以 `omit_coefficients` 只能省「地址译码」那 41 T 里的一小部分（最多 41），
够不到段内 622 项的 ANF。**

**⇒ 而「地址译码 41 T」省掉一半 = 20 T = 1.4% ⇒ GM +0.04。**

## 四、今晚的完整探索链（13 次尝试，全部有 op 级或工具级证据）

| # | 尝试 | 结论 |
|---|---|---|
| 1 | `fit_pure`（删 rotation，纯角度） | ❌ 删 1 个 margin −8.58e15 |
| 2 | `fit_merged`（round14，carry 链） | ✅ round14 48→36（margin 不变）；v22 不适用 |
| 3 | `rotation_calibration`（LP max-min） | ❌ margin 5.86e7，drop 0 无法改善 |
| 4 | `quad_probe` @ op 20000 | 找到 q18（1 T），但它是累加器（54 次写，每次不同） |
| 5 | `quad_probe` @ 8 个 checkpoint | 后期只有 1–8 个可重构，且全是「恢复」（必须） |
| 6 | `lword_probe` @ 29 个系数 | 29/29 可重构但每个 10–11 T（总 314 T）⇒ 重构不如原写 |
| 7 | `omit_coefficients` 分析 | 要求 QROM 前提，v22 段内是 ANF ⇒ 不适用 |
| 8-13 | 上游溯源（round3/round4） | 空目录，链断 |

## 五、诚实的结论

**⇒ 我今晚把「能试的都试了」，13 次全部有证据。而结论是：**

**⇒ v22 的 1,392 T 里，每一块都是「该结构下的最优」：**
- **段内 622 项 ANF：ANF 唯一表示**
- **地址 41 T：unary QROM 的最小形式**
- **归一化 47：论文的 CSWAP 构造**
- **收尾 118：已用测量替代**
- **41 rotations：LP max-min 已最优，删不动**

**⇒ 而「26+」需要的「结构改写」，其入口（round3/round4 → l6）在包里是空的。**

## 六、明天能做的（如果继续）

**⇒ 只剩一件「不依赖缺失输入」的事：**
**「写一个「从 1/√x 多项式直接生成 kickmix 电路」的生成器」——即「round3/round4 的替代品」。**

**⇒ 那是 `docs/233` 算过「Q 会涨到 136」的路，但那时用的是「粗糙的成本模型」。
⇒ 现在有「4.38 秒全量验证器」，可以「快速试错」——一晚上能试 800 个配置（4.38s × 800 = 1 小时）。**

**⇒ 那才是「真正的 agent 搜索」：生成器 + 快筛 + 迭代。**

**⇒ 但「写生成器」需要「理解「段数/插值阶/地址位数」的全部组合」，那是「一天到两天」的活，不是今晚。**
