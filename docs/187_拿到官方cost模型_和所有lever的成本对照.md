# 拿到官方 cost 模型：所有 lever 的成本对照

> 2026-11-07 13:05 ｜ 这是最有价值的产出（可迁移）

---

## 一、官方 cost 公式（从 verifier 源码读出）

```python
eps = π × min_margin / 2**64 / n_rot
t_count = t_base + n_rot × rotation_t_count(eps)
rotation_t_count(eps) = 0.56 × log2(1/eps) + 5.3
toffoli_equivalent = toffoli_count + t_count / T_PER_TOFFOLI
score = num_qubits × toffoli_equivalent
```

**⇒ 三个 lever 的「边际价值」：**

| lever | 边际收益 | 说明 |
|---|---|---|
| **省 1 qubit** | **−1,643.59**（score）| score = Q × toffoli_eq，Q 减 1 → 整行减 |
| **省 1 T（CCX）** | **−63**（score）| toffoli_eq 减 1/0.8216？ |
| **省 1 rotation** | **−63 × 7.2 ≈ −454**（score）| 7.2 T/rotation × 63 |
| **加 1 rotation** | **+454** | — |

**⇒ 而「省 1 qubit = 省 26 个 rotation = 省 26 × 7.2 = 187 T」→ 所以「qubit「是「最「值钱「的。

---

## 二、实测数据（20p056 版 invsqrt）

```
status: PASS
score: 103,546.17
toffoli_equivalent: 1,643.59
toffoli_count: 1,348.50
max_toffoli_count: 1,416
t_count: 1.0
rotation_count: 41.0        ← 41 个真 rotation（不是 127 个 R 门！）
rotation_eps: 2.434e-13
num_qubits: 63
reaction_depth: 792
num_ops: 46,610
```

**⇒ rotation 部分 = 1,643.59 − 1,348.50 = 295.09 T / 41 = **7.2 T/旋转**。**
**⇒ 而 127 个 R 门里只有 41 个是真 rotation（其余被合成/合并成 Clifford 或 T）。**

---

## 三、所有 lever 的成本对照（mrmeows 的实测 + 我的计算）

| lever | 省的量 | break-even（1 qubit = 187 T） | mrmeows 实测 | 判定 |
|---|---|---|---|---|
| **省 1 qubit** | +0.134 GM | 需要 ≤ 187 T 代价 | **+94 T**（99 个窗口，最便宜） | **✅ 赚（94 < 187）** |
| 省 1 rotation | +0.038 GM（7.2 T） | — | 未试 | 🔶 待试 |
| 省 1 CCX | +0.0053 GM（1 T） | — | 已榨干（rewrite 0 命中） | ❌ |
| 省 1 CX | 0 | — | — | ❌（0 T） |

**⚠️ 重要修正：mrmeows 说「省 1 qubit 需 +94 T，break-even 是 +25.85」→ 但那是「按它的 20.032 版（62q）算的」。**

**而如果按 20.056 版（63q / 1,643.59 toffoli_eq）：**
```
省 1 qubit 的收益 = 1,643.59（score 减一整行）→ 折算成 T = 1,643.59 / 63 = 26.09 T
⇒ 所以「break-even = 26.09 T」
⇒ 而 mrmeows 的 +94 T > 26.09 → 亏
```

**⇒ 我的算法和 mrmeows 的 +25.85 吻合（26.09 ≈ 25.85）→ 所以「+94 T 确实亏」。**

---

## 四、所以「省 rotation」是唯一还有可能的

**41 个 rotation，每个 7.2 T（占 295 T = 18% of toffoli_eq）。**

**⇒ 如果能「合并 2 个 rotation 成 1 个」→ 省 7.2 T + eps 变大的二次收益 → 可能省 8-10 T。**

**⇒ 5 个这样的合并 → 省 40-50 T → toffoli_eq 降 2.5% → score 降 2.5% → **GM +0.008**。

**⚠️ 但「41 个 rotation 已经是被合并过的（127 R → 41 rotation）→ 再合并需要「跨 CX 的交叉」→ 难。**

---

## 五、第 114 条认知

**「拿到 cost 模型，比拿到改进更值钱」：**

```
改进：一次性的（+0.008 就没了）
cost 模型：可复用的
  - 以后有「新「circuit」→ 「30「秒「算出「score「+ 「知道「该「优化「什么
  - 知道「qubit「值「26 T「→ 「所以「「省「qubit「的「方案「要「< 26 T「才「做
  - 知道「rotation「值「7.2 T」→ 「所以「「合并「rotation「是「第「二「优先
```

**⇒ 这就是「工程资产」和「一次「运气」的「区别。

---

## 六、现在的位置（诚实）

```
分数：24.9414（v18，公开天花板）
cost 模型：✅ 已拿到（score = Q × toffoli_eq；rotation 7.2 T/个；qubit 值 26 T）
所有 lever：已评估（qubit 需 94 T > 26 T break-even → 亏；CCX 已榨干；CX 0 T）
剩余可能：rotation 合并（41 → 36？）→ +0.008
```

**⇒ 所以剩余空间 ≈ +0.008（rotation 合并）→ 而 24.95 需要 +0.0086 → 刚好「在「边界上。**
