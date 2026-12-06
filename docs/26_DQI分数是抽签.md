# DQI 的分数是抽签：失败的期望值决定一切

> 2026-10-31 22:20 ｜ 来源：`manwithacat/dqi-salt-check-public-frontier`（今晚新发布）
> 这条推翻了我一直以来的「DQI 分数是确定值」的假设

---

## §1 原文（manwithacat 的 README）

> The DQI circuits on the public frontier decode almost every input, but **by design they fail on a few
> rare ones (about 1 in 100,000 to 300,000 shots in our measurements)**.
> The official DQI verifier runs **102,400 shots** whose random draws are seeded from the circuit's
> SHA-256 **merged with a salt**, counts the value and phase errors, and scores `R(eps+) * Q^2 * T`,
> where `eps+` is the 2^-128 Clopper-Pearson upper bound on the error rate.
> **`R` steps up with each error (0 errors: 1.19126, 1: 1.19673, 2: 1.20139, 4: 1.2095).**
> **The final leaderboard uses a private salt, so the number of failures, and with it `R`, is a draw.**
> The public score of a circuit may have been a lucky (or unlucky) one.

---

## §2 R 的阶梯（关键数字）

| 失败数 | R | 相对 0 失败 |
|---|---|---|
| **0** | **1.19126** | — |
| **1** | **1.19673** | **+0.46%** |
| 2 | 1.20139 | +0.85% |
| 4 | 1.2095 | +1.53% |

**⇒ R 的全程跨度只有 1.5%，但它乘在 `Q²T` 上，直接进 cost。**

**单这一项就能让 dqi 的 ratio 摆 1.5%，对应 GM 摆 0.5%。**

---

## §3 这解释了什么

### 3.1 今天 v05 的 +0.035 偏差

| 情形 | 失败数 | dqi ratio | GM |
|---|---|---|---|
| yoyobar 报的（固定盐） | 1 | 60.4478 | 23.13579 |
| **官方 salt（实测）** | **0** | **60.7255** | **23.17116** |

**⇒ 不是「官方 salt 更友好」，而是「抽签抽到了好的一侧」。**

**⚠️ 我 `docs/24` 的结论「官方 salt 更友好」是错的** —— 正确说法是「分数是抽签，一切取决于失败数的期望」。

### 3.2 为什么 heliosli 的 dqi 能到 61.205

**他的 log 写 `0 value / 0 phase errors`。**

**⇒ 他的电路失败率足够低（可能 1 in 300,000），所以在 102,400 shots 下大概率 0 失败。**

### 3.3 失败的期望值 = 关键指标

```
expected_failures = 102400 × failure_rate
```

| 失败率 | 期望失败数 | P(0 失败) | 平均 R |
|---|---|---|---|
| 1 in 100,000 | **1.02** | 36% | ~1.1985 |
| **1 in 200,000** | **0.51** | **60%** | ~1.1945 |
| **1 in 300,000** | **0.34** | **71%** | ~1.1930 |
| 1 in 1,000,000 | 0.10 | 90% | ~1.1916 |

**⇒ 「降失败率」= 「提高期望分数」，即使电路本身一字不改。**

---

## §4 新的优化维度（我之前完全没有）

| 维度 | 影响 | 我之前 |
|---|---|---|
| T / Q | 确定性的，乘进 cost | ✅ 分析过 |
| **失败率** | **乘进 R，是抽签的期望** | ❌ **完全没看过** |

**⇒ DQI 有两个独立的提分杠杆：**
1. **降 Q²T**（确定性）
2. **降失败率**（把 R 的期望从 1.19673 推向 1.19126）

**第 2 条的收益上限是 0.46%（0 失败 vs 1 失败），但它是「免费」的 —— 不改电路，只改「失败率」。**

---

## §5 manwithacat 在做的事

**他跑「每个公开 DQI 电路 × 8 个 salt」，每天一个新 shard：**

```python
N_SALTS = 8
EPOCH = 2026-10-28
DAYS = (now_utc.date() - EPOCH).days
SALT_START = DAYS * 8 + 1     # 每天新 shard，无限累积
SALTS = [""] (仅第一天) + [f"salt-check-{i}" for i in range(SALT_START, SALT_START+8)]
```

**目的：测量「每个电路的失败率分布」，从而知道「它的期望分数」而不是「抽到的那一次」。**

**⇒ 这个 dataset 的 `manifest.csv` 里有「所有三个任务的所有公开电路 + 找到它的 notebook」！**

**⚠️ 这是「公开电路全集」的索引 —— 我应该去拿。**

---

## §6 行动项

| # | 动作 | 理由 |
|---|---|---|
| 1 | **拿 manwithacat 的 dataset**（含 manifest.csv + 所有公开电路） | 一次拿全部，不用再猜 slug |
| 2 | 对每个 dqi 电路算「失败率」（用多个 salt） | 找「期望 R 最低」的那个 |
| 3 | 若某电路的失败率 1/300,000，它在官方 salt 下 71% 概率 0 失败 | 期望分数比 1/100,000 的高 0.4% |

**⚠️ 但注意**：失败率是「电路设计」的属性，改不了。只能「选」——
所以这是「选零件」的判据，不是「造零件」的方向。
