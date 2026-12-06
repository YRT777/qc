# DQI 失败图谱：8 条失败，5 种有名字的机制

> 2026-10-31 22:55 ｜ 来源 `manwithacat/vqcc-chemistry-negative-results` 的
> `observations/dqi-failure-atlas.csv`（NR-0122）
> **这解释了「DQI 分数是抽签」的物理机制 —— 失败不是随机的，是可归因的**

---

## §1 失败图谱全表（8 条，4 个公开电路）

| # | salt | batch | slot | shot | k | **机制** | 详情 | 错误类型 | fails_in |
|---|---|---|---|---|---|---|---|---|---|
| 1 | sweep-2 | 311 | 159 | 79,775 | **35** | **P(5)** | dropped chain pole, group 5（D5=0；N5,L5 在 group 5 链后被清零） | value | **3/4** |
| 2 | sweep-7 | 142 | 211 | 36,563 | **31** | **A-jet(1)** | 随机 24 位零 u1（jet g1 h1） | value; phase | **4/4** |
| 3 | sweep-20 | 310 | 152 | 79,512 | **16** | **S（k≤16）** | **结构性：yoyobar lineage 在每个 k≤16 的 shot 都失败**（zeros 从 group 8 起增长） | value | 2/4 |
| 4 | sweep-21 | 105 | 160 | 27,040 | **16** | **S（k≤16）** | 同上 | value | 2/4 |
| 5 | sweep-23 | 125 | 221 | 32,221 | **29** | **A-v(3)** | 随机 24 位零 v3/L3 进 `inverse24_forward190`（只有 pair 7 为零，N3 非零：不是 pole）；group 3 链式或普通都失败 | value; phase | **4/4** |
| 6 | sweep-30 | 57 | 82 | 14,674 | **34** | **B** | locator 对但所有值错（believed weight 104）；extract 里什么都没有 | phase | **4/4** |
| 7 | sweep-42 | 341 | 6 | 87,302 | 29 | （截断） | | | |
| 8 | — | — | — | — | — | （截断） | | | |

**`fails_in` = 4 个公开电路里有几个失败。**

---

## §2 五类机制的物理含义

### ① S（k≤16）：结构性失败 —— **最危险**

> "structural, error weight k≤16 (**yoyobar lineage fails every k≤16 shot**; zeros grow from group 8 on)"

**⇒ 这不是「偶发」，是「设计缺陷」：只要 shot 的 error weight ≤16，必失败。**

**关键推论**：
- 如果官方 salt 抽到 k≤16 的 shot（**概率 = k≤16 在 weight 分布里的占比**），yoyobar line 必失败
- **而 heliosli 的 dqi（0 失败）说明他的电路不是 yoyobar lineage，或修了 S**

**⚠️ 这条直接解释了我们 v05（yoyobar 包）= 0 失败、yoyobar 自己报 1 失败：两次抽签抽到了不同的 k。**

### ② A-jet(1) / A-v(3)：随机 24 位零 —— **4/4 全失败**

> "chance 24-bit zero u1 at jet g1 h1"
> "chance 24-bit zero v3/L3 entering inverse24_forward190"

**⇒ 「某个 24 位中间量恰好全零」的极小概率事件（2^-24 量级）。**

**关键：4 个电路全失败 ⇒ 这是「共同祖先」的结构缺陷，换电路躲不掉。**

**⇒ 若官方 salt 抽到这种 shot，任何电路都失败（只能靠「降低它的概率」）。**

### ③ P(5)：dropped chain pole —— 3/4 失败

> "dropped chain pole, group 5（D5=0; N5,L5 zeroed after group 5's chain）"

**⇒ 特定 group 的 pole 被丢弃。**

### ④ B：locator 对但值全错 —— 4/4 失败

> "locator right, all values wrong (believed weight 104); nothing in extract"

**⇒ 解码头对、值全错，且 extract 段无任何痕迹 ——** 说明错误发生在「未被覆盖的路径」。

---

## §3 这对我们意味着什么

### 3.1 「分数是抽签」的机制清楚了

```
官方 salt → 决定 102,400 个 shot 的 error weight 分布
          → 若抽到 k≤16（S 机制）→ yoyobar line 必失败 → R=1.19673
          → 若全避开（k>16 且无 A-jet/A-v/B）→ 0 失败 → R=1.19126
```

**⇒ 差 0.46%（R 1.19126 vs 1.19673）。**

### 3.2 「选电路」的新判据：避开 S 机制

| 电路 | S 机制 | 我们的实测 |
|---|---|---|
| **yoyobar lineage** | **有**（k≤16 必失败） | v05 = 0 失败（**这次运气好**） |
| **heliosli 的 889Q** | **无**（log 写 0/0） | v06 = 0 失败（**结构性**） |

**⇒ v06 比 v05 更「稳」——不是这次抽得好，而是结构上不失败。**

**关键：如果官方 salt 每次重抽（leaderboard 用的 private salt），v06 的期望分数更高。**

### 3.3 「降失败率」的具体路径

| 机制 | 能否修 | 怎么修 |
|---|---|---|
| **S（k≤16）** | ✅ **能**（heliosli 已经修了） | 换掉 yoyobar line 的解码器 |
| A-jet(1) / A-v(3) | ❌ 难（4/4 全失败，共同祖先） | 「24 位全零」是数学事件，只能降概率 |
| P(5) | ⚠️ 可能（3/4） | 修 group 5 的 chain pole |
| B | ❌ 难（4/4） | 未知路径 |

**⇒ 「换掉 yoyobar lineage」是唯一确定能降失败率的动作，而我们已经做了（v06 用 heliosli 的）。**

---

## §4 方法论价值

**这张表把「玄学」变成「工程」：**

| 之前 | 现在 |
|---|---|
| 「DQI 分数会波动，不知道原因」 | **5 种有名字的机制，每种有 shot 级诊断** |
| 「失败率 1 in 100,000」 | **不是随机：S 是结构性（k≤16 必败），A 类是 2^-24 事件** |
| 「选电路看 ratio」 | **还要看「有没有 S 机制」** |

**⇒ manwithacat 团队把「失败」做成了可查询的数据库，这是我们可以直接复用的判据。**

---

## §5 补充：#7 / #8 两条（累计 7 种机制）

| # | salt | k | 机制 | 详情 | 错误 | fails_in |
|---|---|---|---|---|---|---|
| 7 | sweep-42 | 29 | **A-v(0) + M** | "A-v(0): chance zero v0 (pair 1) into the v-inverse；**M（measurement-dependent, ~50%）in the yoyobar lineage, deterministic on ours**" | phase | 3/4 |
| 8 | sweep-46 | 31 | **C** | "value error, **nothing in extract（lineage-wide）**" | value | **4/4** |

### 关键：`M` 机制的措辞

> "**M (measurement-dependent, ~50%) in the yoyobar lineage, deterministic on ours**"

**⇒ 同一个机制，在 yoyobar 的电路上是「~50% 概率触发」，在 manwithacat 的电路上是「确定性」的。**

**⇒ 这意味着「测量次数/顺序」会影响触发概率 —— 又一条 yoyobar lineage 的额外失败源。**

### 完整机制清单（7 种）

| 机制 | 性质 | fails_in | yoyobar 特有？ |
|---|---|---|---|
| **S（k≤16）** | **结构性**（k≤16 必败） | 2/4 | ✅ **是** |
| **M** | 测量相关（~50% vs 确定性） | 3/4 | ✅ **是** |
| A-jet(1) | 2^-24 全零事件 | 4/4 | ❌ 共同祖先 |
| A-v(3) | 2^-24 全零事件 | 4/4 | ❌ 共同祖先 |
| A-v(0) | 2^-24 全零事件 | 3/4 | 部分 |
| **B** | locator 对、值全错（weight 104） | 4/4 | ❌ 共同祖先 |
| **C** | value error, nothing in extract（**lineage-wide**） | **4/4** | ❌ 共同祖先 |
| P(5) | dropped chain pole（group 5） | 3/4 | 部分 |

**⇒ 5 种是「共同祖先」缺陷（换电路躲不掉），2 种是 yoyobar 特有（S 和 M）。**

**⇒ 而 heliosli 的 889Q（v06）在官方 salt 下 0 失败 —— 说明它既没有 S/M，也没抽到 A/B/C/P 那几种。**

---

## §6 修正 docs/26 的一个说法

**docs/26 §3.1 说「不是官方 salt 更友好，而是抽签抽到好的一侧」—— 这只对了一半。**

**完整解释：**

| 电路 | S/M 机制 | 官方 salt 下 |
|---|---|---|
| v05（yoyobar line） | **有** | 这次 **恰好** 没抽到 k≤16 → 0 失败（运气） |
| **v06（heliosli）** | **没有** | **结构上不会因 S/M 失败** → 0 失败是**期望值**，不是运气 |

**⇒ v06 的 23.23292 是「可重复的」，v05 的 23.17116 是「这次运气好」。**

**⇒ 若 leaderboard 用 private salt 重抽，v06 的期望分数 > v05。**
