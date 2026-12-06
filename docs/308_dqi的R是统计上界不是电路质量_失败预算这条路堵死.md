# dqi 的 R 是「统计上界」，不是电路质量 —— 「用失败预算换 Q」这条路堵死

> 2026-11-14 11:25 · 余总「先去网上看有没有现成可抄，没有就手搓」
> **结论先行：**
> **① 网上找到 Anthropic 三个设计原则，其中第三条「Using the failure budget」我从没用过，
> 而且 dqi 的分数公式确实是 `R(eps) × Q² × T`、`R = ln2 / -ln(0.5+2√eps)` —— 看起来可换。**
> **② 但实测：我们的电路 **0 失败 / 2,048 shots**（value_errors=0, phase_errors=0）。
> R 完全由「shot 数 + 置信度」的统计上界决定，**不是电路质量**。**
> **⇒ 我们已经在 0 失败上，没有「失败」可以拿去换 Q。这条路堵死。**

---

## 一、网上的情报（三条设计原则）

Anthropic 论文（arXiv:2610.22367）总结的三个原则：

| 原则 | 内容 | 我们有没有用 |
|---|---|---|
| **Conditional routing** | 用受控交换把值送进**单一共享**算术块，而不是每个分支一个块 | ✅ 已在（jday 移植） |
| **Decoding computational history** | 从寄存器残留信息**恢复**分支决策，不存历史栈 | ✅ 已在 |
| **Using the failure budget** | 把「只在罕见输入才需要」的资源去掉，失败只落在那些输入上 | ❓ **从没试过** |

**⇒ 第三条看起来是唯一没碰过的。而且 dqi 的确允许失败（用 R 惩罚）。**

## 二、公式（从验证器源码抄出来的）

```python
def repetition_overhead(eps):
    return ln(2) / -ln(0.5 + 2*sqrt(eps))      # 0 <= eps < 1/16

score = rep_factor * (num_qubits ** 2) * toffolis
eps_plus = clopper_pearson_upper_bound(total_errors, num_shots, log2_delta)
```

**⇒ R 由**实测错误数的单侧置信上界** `eps_plus` 决定。**

## 三、实测：我们电路 0 失败

```
$ python3 experiments/d14/dqi_err.py submissions/v28/dqi.kmb 2048
Q=889 T=383,414
  value_errors: 0
  phase_errors: 0
  empirical_error_rate: 0.000000
  effective_error_rate: 0.006746      ← 2048 shots 的统计上界
  repetition_factor: 1.694460
```

**⇒ 0 失败。R 大只是因为 shot 少（2048）。**

**官方 102,400 shots + log2_delta=-20 时（0 错误）：**

| shots | log2_delta | eps_plus | **R** |
|---|---|---|---|
| 102,400 | -20 | 1.354e-4 | **1.0702** |
| 102,400 | -40 | 2.708e-4 | 1.1013 |
| 2,048 | -20 | 6.769e-3 | 1.6962 |

**⇒ 我们实际的 R = **1.0702**（不是我从 v27 包反推的 1.1647）。**

## 四、顺便修正一个数：dqi 的真实 ratio 是 75.4，不是 69.25

```
R=1.0702, Q=889, T=383,414 ⇒ cost = 324,231,545,407
ratio = 24,439,463,583,672.93 / 324,231,545,407 = 75.38
```

**⇒ 之前 69.25 是用「v27 包声称的 cost」反推的，那个数隐含 R=1.1647（对应 log2_delta≈-98），与验证器实际不符。**

**⇒ 结论：dqi 的 ratio 我低估了 9%，但这不改变「只能动 Q 和 T」这个结论。**

## 五、所以这条路的正式结论

| 判断 | 依据 |
|---|---|
| 「用失败预算换 Q」可行吗 | ❌ **不可行**：我们已 0 失败，R 由统计上界定，没有可交换的失败 |
| R 能压低吗 | ❌ 不能——R 由 shot 数和 delta 定，与电路无关 |
| 那 dqi 只剩什么 | **只有 Q 和 T**（且 Q² 权重） |

**⇒ 第三条原则只适用于「本来就在用完失败预算」的设计；
我们这份（jday 移植）已经是 0 失败的，所以这条原则对我们没有增量。**

## 六、网上还有一条值得记的（关于搬运）

**Kaggle 讨论区（hengck23）原话：**
> 「You can copy others' circuits and fuse them with yours, then make some improvements…
> But in the end, ask yourself, "What did you learn?"」

**⇒ 这正是我们现在的状态：靠拼公开件到 27.29，但没学到「怎么造」。**

---

## 七、🔴 重大更正：我算错了 R（`log2_delta` 传错）

**`verify_submission_dqi.py:58` 是 `DEFAULT_LOG2_DELTA = -128.0`，
但我的脚本 `dqi_err.py` 里写死了 `log2_delta=-20` —— 这是我自己的 bug。**

| 项 | 我之前的（-20） | **正确（-128）** |
|---|---|---|
| eps_plus | 1.354e-4 | **8.664e-4** |
| **R** | **1.0702** | **1.1913** |
| dqi cost | 323,614,985,597 | **360,224,025,977** |
| dqi ratio | 75.51 | **67.845** |

**⇒ 用正确值三项相乘：**
```
invsqrt  26.366（cost 78,766.16）
dqi      67.845（cost 360,224,025,977）
chem     11.370（cost 295,131,129.36）
product  20,338.7  ⇒ GM = 27.2966
```
**⇒ 与榜上 27.29000 对上（差 0.02%，来自 T_mean 的采样）。**

**⇒ 这同时验证了一件事：**我们本地跑三个官方验证器，可以精确复现榜上的分数**——
前提是把 `log2_delta` 用对。**
