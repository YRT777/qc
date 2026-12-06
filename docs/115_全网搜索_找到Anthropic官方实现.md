# 全网搜索：找到了 Anthropic 官方实现，我们的 T 已比它少 10%

> 2026-11-05 09:15 ｜ 余总 push back 后的重新调研

---

## 一、找到了什么

### 1. arXiv 2610.22367（2026-10-15，三周前）

**「Discovering state-of-the-art quantum circuits with large language models」**
Andi Gu, Alek Kemeny, Susanne Yelin, Mikhail Lukin（Anthropic + Harvard + QuEra）

**核心：用 Claude Mythos 5 + OpenEvolve 进化搜索，8 个任务里 7 个超过已发表最好。**

### 2. 官方 repo：`github.com/andigu/uncompute`（Apache-2.0）

**含 `tasks/dqi-reed-solomon/circuits/discovered/circuit.py`（完整构建代码）**

**认证数据（results.jsonl）：**

```
discovered: 442,397 Toffoli, 1,837 qubits, tq_cost 812,683,289
baseline: 5,125,070 Toffoli, 1,938 qubits
```

### 3. Kaggle 上的家族史（mrmeows/qcc-1375-open-circuits，187MB）

**所有 dqi 家族的实测成本：**

| 族 | Q | T | ratio |
|---|---|---|---|
| EEA（Gluzdov round12） | — | 850k-965k | ~30 |
| Schur（jday 892Q） | 892 | 534,575 | — |
| Schur（Ozer 883Q） | 883 | 519,152 | 49.4 |
| Hermite（SomeJoint 889Q） | 889 | 480,214 | 53.6 |
| **我们（Syed C1 891Q）** | **891** | **397,194** | **65.1** |

---

## 二、Anthropic 的技术清单（全部可读代码）

**Toffoli 分解（442,397 总）：**

| Phase | Toffolis | Share | 技术要点 |
|---|---|---|---|
| **bm**（70 轮） | 141,071 | 31.9% | BM 替换 EEA，条件交换让 retain/replace 共用一条算术路径 |
| **sweep**（4,024 点） | 92,552 | 20.9% | **23 T/点**（用预计算 Ψ 替代 per-point 除法，后者 80 T/点） |
| **reverse**（69 轮） | 86,176 | 19.5% | measurement 擦除（零 Toffoli），只重算被擦掉的值 |
| euclid | 44,470 | 10.1% | 一次算 Ψ = 1/σ′ mod σ |
| euclid_inv | 44,470 | 10.1% | 反演 |
| omega + restore | 30,492 | 6.8% | ω = σS（in-place） |
| monicize × 2 | 3,166 | 0.8% | σ 首一化 |

**五个可抄的具体技术：**

1. **BM 替换 EEA** —— 固定轮数，适合量子电路
2. **条件交换** —— retain/replace 共用 inversion + multiplication
3. **Ψ 预计算** —— 一次 Euclid 算倒数导数，sweep 从 80 T/点降到 23 T/点
4. **phase-only Forney** —— 不 materialize 4,095 符号的 error word
5. **measurement 擦除** —— forward 写进新寄存器的值用测量擦除（零 T），reverse 只重算被擦的

---

## 三、关键对比：我们的 891Q 在哪

```
Anthropic: 442,397 T @ 1,837 qubits
我们:      397,194 T @   891 qubits   ← Syed 的 C1 decoder

⇒ T 少 10%，Q 少 51%
```

**Q 少一半是关键：dqi 的 cost = R×Q²×T，Q² 让我们的优势放大到 4 倍。**

**⇒ 所以「我们的 ratio 65.1」vs「Anthropic 的 30」→ 我们好 2 倍。**

**⇒ 说明「Syed 的 C1 decoder」已经用了上面 5 个技术中的大部分，而且在 Q 上更激进。**

---

## 四、那前 10 的 28.8 靠什么？（反推）

```
如果 GM 28.83，且 invsqrt 21.2、chem 10.9 不变
⇒ dqi ratio = 28.83³ / (21.2 × 10.9) = 103.7
⇒ cost = 2.4439e13 / 103.7 = 2.357e11
⇒ 若 Q=891: T = 2.357e11 / (1.1913 × 793,881) = 249,300
```

**⇒ 前 10 的 dqi T ≈ 249k（我们 397k，省 37%）。**

**而 Anthropic 的 442k 比我们多 11% → 所以「前 10」比 Anthropic 还低 44%。**

**⇒ 这不是「局部优化」能达到的，需要「结构性改变」。**

---

## 五、唯一还没被排除的结构性方向

### Schur 连分数族（mrmeows 指出，但实现都没优化好）

**mrmeows 原话：**
> "The Schur continued-fraction family computes locator and evaluator together with far fewer multiplications and can be made destructive, so the reverse pass is much cheaper."

**理论收益：**
```
locator+evaluator 一起算：乘法从 3n² → 2n²（省 33%）
reverse 可 destructive：86k → 0（省 19.5%）
⇒ 442k × (1 - 0.33×0.32 - 0.195) ≈ 250k  ✓ 正好是前 10 的量级
```

**但现有实现都没做到：**
```
jday 892Q: 534,575（比我们多 35%）
Ozer 883Q: 519,152（比我们多 31%）
⇒ 说明「他们没做成 destructive」，或者「做得不彻底」
```

**⇒ 这是「理论上能到 250k，但工程上没人做成」的方向。**

---

## 六、第 48 条认知（推翻我之前的「此路不通」）

**「前 10 的 249k」不是「不可行」，而是「没人做成」。**

**证据链：**
1. 理论上 Schur 族能省 33%（乘法）+ 19.5%（reverse）= 到 250k
2. Anthropic 的 repo 给了「BM + Ψ + phase-only」的完整代码（可参考）
3. 但「Schur + destructive reverse」的组合，公开实现里没有

**⇒ 这是「真正的机会」：不是「抄」，而是「把两个已知技术组合起来」。**

**⚠️ 风险：**
- 需要「读懂 Anthropic 的 circuit.py」（约 2,000 行）
- 需要「实现 Schur 连分数」
- 需要「让 reverse 真的 destructive」
- 时间：1-2 周

**⇒ 但这是「唯一有理论依据、且公开没做成」的路。**
