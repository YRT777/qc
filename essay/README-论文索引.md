# 论文索引

> 核验标记：**✅** = 已联网核验出处 ｜ **🔶** = 待核对（**绝不给未核验的文献编造卷期页码**）
> 「与本赛题的关系」必须写**具体可用的机制或数字**，不能只写"相关"。

---

## 本赛题的方法论支柱（三根）

| # | 支柱 | 一句话 | 对应题 |
|---|---|---|---|
| 1 | **kickmix 可验证结构** | 只用可逆经典门 + 对角相位 + 测量反计算 ⇒ 经典 CPU 线性时间 fuzz 测试 | 全部 |
| 2 | **Fiat–Shamir 播种的模糊测试** | 用提交文件的盐化哈希做随机种子，无隐藏测试集、改动即换样本 | 全部 |
| 3 | **容错成本模型** | 电路成本 ≈ Toffoli 数（决定运行时间）× 逻辑比特数（决定机器规模） | 全部 |

---

## A_竞赛与基准

| 状态 | 文献 | 与本赛题的关系 |
|---|---|---|
| ✅ | **Khattar, Rubin, Gidney, Broughton, Low, Babbush.** *Leveraging verifiable structure in quantum circuits to find more efficient compilations with agentic AI.* arXiv:**2610.23832**（2026） | **本赛配套论文**。定义三个 benchmark、验证保证、kickmix 库。给出 invsqrt 基线 **260 qubits / Toffoli 等效 7,988**。信息源第一优先级 |
| ✅ | **Babbush et al.** arXiv:**2603.28846**（2026） | kickmix 概念的来源（用于估算破解 ECC 的成本）。解释了为什么"只含经典逻辑的量子子程序"可以经典验证 |
| ✅ | Kaggle 官方 overview / metric notebook / starter notebook | 规则与打分器的**权威实现**。已归档 `notebooks/public/` |

---

## B_量子算法（三题的科学背景）

| 状态 | 文献 | 与本赛题的关系 |
|---|---|---|
| ✅ | **Rubin et al.** *Warm dense matter stopping power.* **PNAS 2024**, doi:10.1073/pnas.2317772121 | 题 I 的物理背景。给出 218 电子 / 23,653 电子对 / 每时间步的规模，解释了为什么 1/√x 是瓶颈 |
| ✅ | **Jordan et al.** *Decoded Quantum Interferometry.* **Nature 2025**, doi:10.1038/s41586-025-09527-5 | 题 II 的算法来源。DQI 把 OPI 优化问题转成 RS 译码 |
| ✅ | **Khattar et al.** arXiv:**2510.10967**（2025） | 题 II 的成本估算：DQI 用**约 5.72×10⁶ Toffoli** 可解经典难解的 OPI 实例；**RS 译码占 >90%** 电路成本 |
| ✅ | **Reiher et al.** *Elucidating reaction mechanisms on quantum computers.* **PNAS 2017**, doi:10.1073/pnas.1619152114 | 题 III 的化学背景（FeMoCo / 固氮酶） |
| ✅ | **Low et al.** *DF-THC.* **PRX 2025**, doi:10.1103/pb2g-j9cw | 题 III 的算法来源。张量分解成平方和 + QROM 装载 + Givens 旋转 |

---

## C_电路编译与算术

| 状态 | 文献 | 与本赛题的关系 |
|---|---|---|
| 🔶 | 定点倒数平方根的量子电路（Newton-Raphson 变体） | 题 I 官方参考实现即 `nr_reference_circuit.py`。**需找正式文献**（待检索） |
| 🔶 | Horner 法多项式求值的可逆实现 | 阴性结果提到"32 位 Horner 表"，说明参考电路用了 Horner 展开。**待找文献** |
| 🔶 | 可逆算术电路的门数下界 | 判断 invsqrt 63→62 比特是否真封死需要理论依据 |

**待检索关键词**：`reversible arithmetic circuit lower bound`、`quantum fixed-point inverse square root`、
`Toffoli count minimization`、`Gidney windowed arithmetic`

---

## D_张量分解与 QROM

| 状态 | 文献 | 与本赛题的关系 |
|---|---|---|
| 🔶 | **Berry et al.** *Qubitization of arbitrary basis quantum chemistry…* (2019) | QROM / select 的标准构造。题 III 的装载成本基准 |
| 🔶 | **Babbush et al.** *Encoding electronic spectra in quantum circuits with linear T complexity.* **PRX 2018** | QROM 的线性 T 复杂度构造，题 III 的直接工具 |
| 🔶 | **Lee et al.** *Even more efficient quantum computations of chemistry through tensor hypercontraction.* **PRX 2021** | THC/DF-THC 分解的原始工作，决定 (R,B,C) 参数的含义 |

**待检索关键词**：`QROM T complexity`、`tensor hypercontraction quantum chemistry`、
`Givens rotation network`、`block encoding lambda`

---

## E_纠错码与 DQI

| 状态 | 文献 | 与本赛题的关系 |
|---|---|---|
| 🔶 | **Reed–Solomon 译码：Berlekamp–Massey 算法** | 社区有 BM 解码器路线（"Gu 的论文 BM 方法比率约 14.2"，但用 2× 量子比特） |
| 🔶 | **Reed–Solomon 译码：Sugiyama / 扩展欧几里得（EEA）** | 官方参考电路走这条（"reversible Reed–Solomon syndrome decoder (EEA)"） |
| 🔶 | **Schur 补 / Schur 解码器** | 公开最优 DQI 走这条（Alex Chilton 的 883-qubit Schur 解码器） |

**待检索关键词**：`reversible Berlekamp-Massey`、`quantum Reed-Solomon decoder`、
`Schur complement decoder`、`error locator polynomial quantum circuit`

---

## F_验证与模糊测试

| 状态 | 文献 | 与本赛题的关系 |
|---|---|---|
| ✅ | **Fiat & Shamir** (1986) *How to prove yourself: practical solutions to identification and signature problems.* | 验证器用它的思想：**用提交内容的哈希做随机种子**，实现"非交互式"验证，无法预先算出测试输入 |
| 🔶 | 性质测试（property-based testing）/ 模糊测试理论 | 理解"通过 10 万次随机测试 ⇒ 失败率 < 0.1%"的统计保证 |
| 🔶 | 量子程序验证（equivalence checking） | 理解为什么"一般量子电路不可经典验证"、kickmix 的限制在哪 |

**待检索关键词**：`quantum circuit equivalence checking`、`property-based testing quantum`、
`randomized verification approximate correctness`

---

## 引用纪律

1. **引用前必须核验**作者 / 出处 / 年份 / DOI 四项，错一项就是错的。
2. 一旦在计划或结论里引用了某方法论，**当天必须把论文入库**（PDF + 更新本索引 + 写清"为什么对我们重要"）。
   "引用 ≠ 入库"。
3. **制定/修改方案前必须先读本索引**，方案里每个方法论都要有对应论文。
4. 下载校验：`%PDF` 头 + 文件 > 50KB（防 404 页面）。
5. **不许给未核验的文献编造卷期页码** —— 标 🔶 就好。

---

## 入库操作

```bash
cd essay/<分类目录>
curl -sL "https://arxiv.org/pdf/XXXX.XXXXX" -o <短名>.pdf
head -c 4 <短名>.pdf    # 必须是 %PDF
ls -lh <短名>.pdf       # 必须 > 50KB
```

然后回到本文件，把 🔶 改成 ✅，补「与本赛题的关系」列的具体机制或数字。

---

## G_QROM 与数据装载（2026-10-31 补，来自 QC 竞赛实战）

> **为什么补这一节**：竞赛里 QROM 成本公式用了 20 天，才查到出自 Babbush 2018 §III.C。
> 每条都标「与本题的关系」的具体数字。

| 状态 | 文献 | 与本题的关系（具体机制/数字） |
|---|---|---|
| ✅ | **Babbush, Gidney, Berry, Wiebe, McClean, Paler, Fowler, Neven (2018)**<br>*Encoding Electronic Spectra in Quantum Circuits with Linear T Complexity*<br>PRX 8, 041015 ｜ arXiv:**1805.03662** | **QROM 的标准构造**：`T = L/2^k + M(2^k−1)`。我们的 `QR(L,M)` 公式出自此处（§III.C）。<br>官方 `init_lookup` 是朴素 `L·M`（实测 2,046 T / 2048×40） |
| ✅ | **Low, Kliuchnikov, Wiebe (2018)**<br>Select-Swap QROM | `T = 2⌈N/K⌉ + 4b(K−1)`（dirty ancilla）；`K_opt = sqrt(N/(2b))` |
| ✅ | **Berry, Khattar, Lee et al.**<br>QROAMClean（见 Qualtran 实现） | `T = ⌈N/K⌉ + b(K−1)`（clean）；**adjoint 只要 `⌈N/K⌉ + K`** |
| ✅ | **Khattar & Gidney (2025)**<br>*Rise of conditionally clean ancillae*<br>Quantum 9, 1752 ｜ arXiv:**2407.17966** | **skew tree unary iteration = 1.25N − 1**（dirty ancilla）；balanced tree = 1.5N；<br>Babbush 不分块 = N−1。含 `skew_data` 变换（对随机数据无效，实测 50%→50%） |
| ✅ | **arXiv:2607.28260 (2026)**<br>*Optimal T Counts under Sparsity: from QROM to State Preparation* | 稀疏 QROM 的 **T 下界** `O(n + min{s, √(s(m+log(2^{n+1}/s)))})`。<br>要求 `s << 2^n`；我们的差分表 50% 非零，不适用 |
| ✅ | **Qualtran (arXiv:2409.04643)** | **官方库，含 QROM / SelectSwapQROM / QROAMClean / QROAMCleanAdjoint 的精确 T 公式** |
| ✅ | **Gidney (2018)**<br>*Halving the cost of quantum addition*<br>Quantum 2, 74 ｜ arXiv:**1709.06648** | **测量基反计算**（`del_and` 零 T）的理论依据；实测 invsqrt 用 50.2% |
| ✅ | **Häner, Roetteler, Svore (2017)**<br>*Factoring using 2n+2 qubits*<br>arXiv:**1611.07995** | **就地 Toffoli 乘法**；dqi 的 in-place 24×24 乘法改造参考 |
| ✅ | **Mottonen, Vartiainen, Bergholm, Salomaa (2004)**<br>arXiv:**quant-ph/0407010** | 均匀受控旋转（UCR）；invsqrt 的 41 旋转属此类 |

**⚠️ 未解决的**：heliosli/Agniv 的装载 **278 T/条**（优于 Babbush 425 与 QROAMClean 404），
**未找到对应文献** —— 疑似 skew tree 或私有构造。

---

## 🆕 2026-11-15 补录（网上新检索到的三篇，之前完全没入库）

| 入库 | 论文 | 关键结论 | 对我们的意义 |
|---|---|---|---|
| ✅ | **Motlagh & Pocrnic (Xanadu, 2026-05)**<br>*Halving the cost of QROM*<br>arXiv:**2605.20334** | 用 **SelectCopy 替代 SelectSwap**，把脏 ancilla 下的 QROM 从 `2N/λ+4b(λ−1)` 降到 `2N/λ+2b(λ−1)+2λ−6`；再用**顺序比特包**降到 `(1+1/b)N/λ`（约减半） | 若 chem loader 是标准 QROM 结构，可省一半；**但我们实测 269 T 已比 naive QROM(1220,8)=1220 好 22 倍**，说明它不是 QROM ⇒ 不直接适用 |
| ✅ | **Motlagh & Pocrnic (Xanadu, 2026-10)**<br>*Halving the cost of QROM again via dense encoding*<br>arXiv:**2610.02321** | **用 Z 和 X 两个基底在一个脏 qubit 里存 2 bit** ⇒ 主导项从 `2N/λ` 降到 `N/λ`，与顺序比特包合用是 `½(1+1/b)N/λ`，**比 SelectSwap 快约 4 倍** | 同上的判断；但这是「脏 qubit 利用率」的通用新思路，值得记住 |
| ✅ | **Martiel & Mukhopadhyay (2026-06)**<br>*Graphical and algebraic methods for Boolean factoring*<br>arXiv:**2606.04038** | 把 ESOP/SOP 分解建模成**二分图的最小双团覆盖**，AND 数比 EXORCISM-4 **少至 5 倍**；另有多元 Horner 的快速代数法 | **这是唯一可能打到我们 loader 的**：loader 的 269 个 AND 就是 AND 数；但需实现双团覆盖算法（无公开代码） |

**⚠️ 更新那条「未解决」**：索引末尾记的「heliosli/Agniv 装载 278 T/条，未找到文献」——
现在有了两个候选解释：①QROM 密集编码/顺序比特包 ②布尔分解的双团覆盖。
**都还不能确认，因为我们的 loader 实测已比标准 QROM 好 22 倍 ⇒ 更像私有构造。**
