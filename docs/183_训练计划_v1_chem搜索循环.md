# 训练计划 v1：chem 的 agent + verifier 搜索循环

> 2026-11-07 10:45 ｜ 按复盘的正确方法执行

---

## 一、目标（可量化）

| 项 | 当前 | 目标 | 判据 |
|---|---|---|---|
| chem λ_eff | 46.8928 | **≤ 46.85** | 理论下界（maoxin 算的） |
| chem ratio | 11.198 | **≥ 11.21** | cost ≤ 299.3M |
| GM | 24.9414 | **≥ 24.95** | 需要 +0.0086（三个任务合计） |

**⚠️ 注意：chem 单独到不了 24.95（chem 的 0.09% 只值 +0.008）→ 所以这个计划的目标是「榨干 chem」，不是「到 24.95」。**

---

## 二、搜索空间（4 个 lever，按成本排序）

| # | Lever | 工具 | 单次成本 | 预期收益 |
|---|---|---|---|---|
| **1** | **gauge（Gram-preserving 列旋转，降 LCU one-norm）** | `upstream/gauge.py` | 10 秒 | λ −0.5 ~ −2（如果不被 maoxin 做过） |
| **2** | **refit 微调（lr/leak/cap 网格）** | `rank_refit.py` | 8.5 秒/100 步 | λ ±0.1 |
| **3** | **coalescence（merge columns，C60→C59）** | `ensemble_coalescence.py` | 30 秒 | V 变小 → T 降（但要重编译） |
| 4 | QAT（7-bit words） | `upstream/qat.py` | 小时级 | Q 砍半（但要重搜 plan） |

**⇒ 先做 1 和 2（只改 W，不改 circuit，10 秒级）。**

---

## 三、每轮流程（严格）

```
输入：当前最好的 submission.npz（W, H2_I, angle_words, ...）

第 1 步：gauge（12 → 40 sweeps）→ 得 W_gauge
第 2 步：算 λ_gauge（用 dft_eval）
第 3 步：如果 λ_gauge < λ_best → 存为新 best；否则丢弃
第 4 步：refit（gauge 后，lr/leak/cap 随机网格）→ 得 W_refit
第 5 步：算 λ_refit
第 6 步：如果 λ_refit < λ_best → 存为新 best
第 7 步：记录（step, λ, 参数, 是否改进）

停止条件：
  - λ_best ≤ 46.85（理论下界）
  - 或 连续 50 轮无改进
  - 或 跑满 500 轮
```

---

## 四、验证管线（每有改进就跑）

```
新 W → 组 submission.npz（其余字段不变）
     → 用 toolkit/runtime 的 dfthcsos.verify（40 秒）
     → 如果 PASS 且 cost 更低 → 组 v19 → 提交
```

---

## 五、预期（诚实）

| 场景 | 概率 | 结果 |
|---|---|---|
| gauge 有效（maoxin 没榨干） | 30% | λ −0.5 → ratio 11.32 → GM +0.02 |
| refit 有效 | 20% | λ −0.1 → GM +0.005 |
| 都无效 | 50% | λ 不变 → 24.9414 |

**⇒ 所以这个计划的期望收益是 +0.01 以下，但「成本只有 1-2 小时」，而且「如果有效就是净赚」。**

---

## 六、执行纪律（严格）

1. **每轮必须记录**（step, λ, 参数）到 `experiments/chem_refit/search_log.jsonl`
2. **任何改进必须验证**（跑 dfthcsos.verify，40 秒）
3. **不改 circuit**（只改 W/H2_I，所以不需要重编译）
4. **不提交未验证的**（PASS + cost 更低才提交）
5. **每 50 轮写一次进展**（文档）
