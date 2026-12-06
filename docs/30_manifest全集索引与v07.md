# manifest.csv：所有公开电路的「全集索引」（终于不用猜 slug 了）

> 2026-10-31 23:55 ｜ 来源 `manwithacat/vqcc-apache-public-circuits`（1.7 GB zip）

---

## §1 这个 dataset 是什么

| 内容 | 规模 |
|---|---|
| `circuits/` | **1,859 个 kmb**（chemistry 15×117 组 / dqi 31 / invsqrt 25） |
| **`manifest.csv`** | **173 行 × 43 列 = 所有电路的完整索引** |
| `factorizations/` | **119 个目录**（化学的分解方案，含 weights） |

**关键列：**

```
task, sha256, sha12, qubits, source_notebook_url, author, notebook_title,
release_date, local_task_score, local_score_tier,
dqi_zero_failure_cost, dqi_expected_cost,
R, B, C, J, error_1_mHa, lambda_eff, T_total, Q_total,
factorization_path, core_author, change_summary, ...
```

**⇒ 这是「一次拿全」，不用再猜 notebook slug。**

---

## §2 ⭐ 关键发现：invsqrt 的最优不是我们用的那个

**按 `local_task_score`（= cost，越小越好）排序的 25 个 invsqrt：**

| SHA | Q | cost | 作者 | 备注 |
|---|---|---|---|---|
| **`bce2948ff24e`** | **62** | **100,568.5** | **Ehan Mallick** | **`invsqrt 20.65: two 3-to-2 AND merges on y6225`**，2026-10-31 07:12 |
| 2366b67cf072 | 62 | 100,692.6 | Leo Tang | |
| **`67482db6c538`** | 62 | 100,692.6 | **yoyobar** | **v06 用的这个** |
| 32d3e7d26c49 | 62 | 100,940.5 | Dmitrii Gluzdov | |
| 6dbb98b34c3b | 62 | 100,940.6 | Ahmed Berat Özer | |
| a568bc793481 | 62 | 101,002.5 | yoyobar | |
| 35bfb6b5a202 | 63 | 102,286.2 | manwithacat | |
| 9a8627c81283 | 63 | 102,349.2 | Akmal Xodarev (Busya) | = busyaprime 的 |
| 07314803a092 | 63 | 102,664.2 | Akmal Xodarev | |
| 0766a111a76f | 63 | 103,546.2 | mrmeows | |
| … | | | | 剩下 15 个更差（最差 258Q/1.99e6） |

**⇒ `bce2948ff24e` 比 yoyobar 低 124.1（−0.124%）。**

### 他的改进（从标题就能看出）

> **"two 3-to-2 AND merges on y6225"**

**⇒ 把两个「3-to-2 AND」（需要 3 个 CCX 的 AND 链）合并成 2 个 → 省 2 个 CCX。**

**实测：静态 T 1,495（yoyobar 1,497，正好少 2）✓**

---

## §3 ⭐ 另一个发现：heliosli 的 dqi 其实是 Agniv Banerjee 的

**manifest 里 `af180f734f78`（我们 v06 用的 dqi）：**

```
author: Agniv Banerjee
notebook_title: QCC DQI 889 Two Halves
local_task_score: 402,702,373,901.5
```

**⇒ 「two halves」这个说法来自 **Agniv Banerjee（SomeJoint 团队）**，heliosli 只是把它组装进完整包。**

---

## §4 v07 提交

| 项 | 值 |
|---|---|
| 版本 | **v07_invsqrt2065** |
| ref | **57841375** |
| 改动 | 只换 invsqrt：yoyobar 100,692.6 → Ehan Mallick 100,568.5 |
| 预期 GM | **23.2418**（+0.0089） |
| 结构校验 | 通过（1 个 WARN，多余键，无害） |

**计算：**
```
invsqrt: 2,076,774.23 / 100,568.5 = 20.6501（原 20.6249）
dqi:     61.2046（不变）
chem:    9.9343（不变）
GM = (20.6501 × 61.2046 × 9.9343)^(1/3) = 23.2418
```

---

## §5 方法论价值：这次终于「扫全了」

| 之前 | 现在 |
|---|---|
| 靠猜 notebook slug（漏了 heliosli 一周） | **manifest 一次拿全 173 个电路** |
| 不知道哪个更好（只看 log） | **按 `local_task_score` 排序** |
| 不知道 dqi 的「期望成本」 | **manifest 有 `dqi_expected_cost` 列** |

**⚠️ 但 `dqi_expected_cost` 全是 NaN** —— manwithacat 还没填。
**⇒ 那正好是我们 `docs/26` 提出的「用失败率算期望」的工作，可以自己做。**

---

## §6 剩余可扫的

| 项 | 状态 |
|---|---|
| chemistry 117 组 × 15 条 | 未扫（但 chem 已到 λ 地板，收益小） |
| **factorizations/ 119 个分解** | **未扫（可能含更低 λ 的 weights）** |
| dqi 31 个（已扫 23，另 8 个可能更深） | 部分 |
| invsqrt 25 个（已扫全部，最好的已用） | ✅ 完成 |

**⇒ 下一步可扫 `factorizations/`（119 个化学分解，找 λ 最低的）。**
