> 📌 原编号 177（与另一篇重号），2026-11-08 重命名为 214。

# 177 · 跟版「发现更优零件」是假的：脚本基准里 v17 的 chem 记错 0.23%

日期：2026-11-07 09:19–09:35 ｜ 执行：`src/thc/auto_track.py`（automation 每日跟版）

---

## 一句话结论

**没有更优零件，不组装、不提交。**
脚本报的「chem 299,667,305 比当前 300,353,906 好 0.23%」是**假阳性**——
根因是脚本 `BEST['chem']` 记错了：v17 的真实 chem = **299,673,103.43**（官方 verifier 本地实测），
不是 300,353,906。拿真值去比，alexchilton 那份只「好」**0.0019%**，是 `lambda_eff` 的采样噪声，
连 0.1% 门槛的 1/50 都不到。

---

## 一、脚本报了什么（原样）

```
[2026-11-07 09:19:48] 扫到 25 个 kernel
[2026-11-07 09:19:48] 标题带分数的: 4 个
[2026-11-07 09:19:48] 未处理过的: 4 个
[2026-11-07 09:20:55]   cost: {'invsqrt': 97746.9, 'dqi': 374767710993.62, 'dfthcsos': 299667305.06}
[2026-11-07 09:22:13] ★ 发现更优零件：
[2026-11-07 09:22:13]   chem: 299,667,305.06（当前 300,353,906.00，好 0.23%）  来自 alexchilton/24-94-lb-verified-three-task-portfolio
```

本轮 4 个新带分 kernel：

| kernel | 处理情况 |
|---|---|
| `ozertuu/24-9412-sota-multi-task-quantum-frontier-v6` | 下载了，日志里没有标准 cost 行 ⇒ 未解析（由 receipts 补，见下） |
| `alexchilton/24-94-lb-verified-three-task-portfolio` | 解析成功，**就是它触发了误报** |
| `shedrackaji/vqcc-portfolio-24-9` | 下载了，只有 `verify.json PASS`、无数字 ⇒ 未解析 |
| `maoxin123/lb-24-94-chem-weight-refit-on-syed-loaders` | **被 `new[:3]` 截断，本轮没下**（它是 alexchilton 的 chem 上游来源） |

---

## 二、实测（官方 verifier，本地跑三份 chem）

用本仓库自带的官方评分包 `data/raw/verifiers/dfthcsos/verify.py` 直接跑，
`score = lambda_eff × T_total × Q_total`：

| 来源 | score | Toffoli | qubits | 电路数 | brot | 与 v17 差 |
|---|---:|---:|---:|---:|---:|---:|
| **v17（已提交，LB 24.94081）** | **299,673,103.43** | 14,966 | 427 | 15 | 8 | — |
| alexchilton/24-94 | 299,667,305.06 | 14,966 | 427 | 15 | 8 | **−0.0019%** |
| shedrackaji/24-9 | 299,671,051.22 | 14,966 | 427 | 15 | 8 | −0.0007% |
| ozertuu/24-9412（其 receipts 自报） | 299,667,341.53 | — | — | — | — | −0.0019% |

**三份的 Toffoli、qubit、电路数、brot 全部相同 ⇒ T×Q 完全相同。**
score 的差异 100% 来自 `lambda_eff`（`lambda_eff` 的 seed 由 submission 的 sha256 派生，
不同 npz → 不同 seed → 抽样噪声）。差异量级 0.0007%–0.0019%，纯噪声。

---

## 三、根因：`BEST['chem']` 记错（第三次 cost 记账错误）

用 receipt 里的 `per_task_cost` / `per_task_ratio` 反解出三个 reference：

```
invsqrt ref = 2,076,774.23
dqi     ref = 24,439,463,583,672.93
chem    ref =  3,355,599,588.32
```

代入反算几何均值：

| 组合 | chem 取值 | 反算 gm | 与实际 LB 24.94081 |
|---|---|---:|---|
| v17 真实文件 | 299,673,103.43 | **24.94082** | ✅ 吻合（差 0.00001） |
| 脚本旧基准 | 300,353,906.00 | 24.92196 | ❌ 差 0.019，对不上 |

⇒ **300,353,906 根本不是 v17 的 chem**。它是 `docs/172` 里一次误转写留下的数字，
被我抄进了脚本 `BEST`，于是每天拿它当基准，任何 ~299.67M 的 chem 都会被判成「好 0.23%」。

这与 `docs/172` 记录的那次「v17 提交描述写 302.20M」是同一类错误：
**chem 的 cost 反复被记错，因为它是三项里唯一没有在台账里本地复算过的。**

---

## 四、为什么这三份 chem 其实是同一个零件

15 个 `angle_k_*.kmb` 逐个 sha256 对比：**全部相同**（v17 vs alexchilton）。

只有 `dfthcsos/submission.npz` 不同：

| 来源 | npz sha256（前 12） | npz 键数 |
|---|---|---|
| v17 / ozertuu 24-941 | `9a262951506c` | 7 |
| alexchilton 24-94 | `388b6a7ee7d8` | 9（多 `brot`、`offset_W`） |
| shedrackaji 24-9 | `a71c16647eee` | — |

多出来的 `brot` / `offset_W` 是**权重重拟合**的产物——它只改精度（`lambda_eff`、E_gap 的余量），
**不改电路的 Toffoli/qubit 数**，所以成本一点没动。这就是「weight refit」的全部含义。

---

## 五、已做的修正

`src/thc/auto_track.py`：

```python
# 修正前
BEST = {'invsqrt': 97747.22, 'dqi': 374771517852.0, 'chem': 300353906.0, 'gm': 24.94081}
# 修正后（+ 纠错注释，写明实测来源与 gm 反算依据）
BEST = {'invsqrt': 97747.22, 'dqi': 374771517852.0, 'chem': 299673103.43, 'gm': 24.94081}
```

用新基准重算本轮三份候选：**全部不触发**（最优项也只到 +0.0019%）。
脚本从此不会再拿 24.94 的 chem 当「新零件」上报。

---

## 六、遗留与下一步

1. **`new[:3]` 截断**：本轮 4 个新 kernel 只跑 3 个，`maoxin123/lb-24-94-chem-weight-refit-on-syed-loaders`
   被跳过（它是 alexchilton 的 chem 上游，已知 ≈299.667M，遗漏无损失，但机制上该修成 `new[:6]`）。
2. **两个 kernel 的 cost 读不到**：`ozertuu/24-9412` 与 `shedrackaji/24-9` 的日志只有
   `PASS`、没有数字（第 6 种格式）。它们都有 `receipts/summary.json` 可用——解析器可加一条
   「优先读 receipts/summary.json 的 per_task_cost」。
3. **本轮的实质增量 = 0**：三项都已并列全社区最低。chem 这一支的 T×Q（14,966 Toffoli / 427 qubit）
   在多份公开包里完全一致 ⇒ **chem 已到当前电路族的地板**，再等也只是权重微调（不动成本）。
4. **台账待补**：`00_思路档案/08_索引_提交与分数.md` 的 v11–v17 行仍缺（非本任务范围）。

---

**不提交。** 提交不可逆，且本次没有任何一项达到 0.1% 门槛（实测最大 0.0019%）。
