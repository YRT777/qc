# 今天三份 checkpoint 核验，两条纠错我验过了

baseline = 公众 chem public_r9（Q=405 T=12,872 score 244,309,441）与 checkpoint 05 的成本模型

## 一、它纠我两处名字，都对

**⇒ 我 557 之前写的两个来源都写错了，它给了准确名，我立刻试了：**
```
Accelerator/quantum-circuit-compilation-clean      ⇒ 404，不存在
Acceleratorer/quantum-circuit-compilation-clean    ⇒ HEAD 6e74b3e，存在，43 MB

syed3000/vqcc-quantum-circuit-portfolio            ⇒ 403
syed3000/vqcc-own-circuit-portfolio                ⇒ 可以列文件
```
**⇒ 两个都是我拼错了。它替我把名字找对了。**

## 二、loaders 代码真的找到了

**⇒ clone 之后，截图指的那个位置是 `experiments/exp-074/`：**
```
module/build_chemistry.py      238 行，带 payload（564 KB）
module/payload/v20_loader_programs.b85
module/payload/chemistry_weights.b85
```

**⇒ 它的 README 写明：这是「Goodpjw2008's source-built V20 chemistry loader」的移植。**
**⇒ 它自己实测 3,325 T/pass，而 notebook 报 3,118 —— 差 6%，没复现。**

**⇒ 所以这份代码比公众件（3,225 T/pass）还差 3%。可以读，不能直接用。**

**⇒ 已放进 `handoff/chem/loader_sources/exp074/`（620 KB）。**

## 三、checkpoint 05 里最硬的两条

**① 15 个 loader 的全部 3,225 个 CCX，逐个试三种删除，0 可删**
```
删 CCX 单独
删 CCX + 它的 CZ 修正
删 CCX + 它的 HMR 和全部修正
⇒ 全定义域 1,219 地址 × 3 个测量种子，0 个可删
```
**⇒ 门级封死，这次是穷举的。**

**② 贵/便宜的分野来自表，不是电路**
```
成本模型 products = Σ(30 个输出位) ceil(r/2)
r = 77×16 (high×low) 真值矩阵的 GF(2) 秩，对 batch delta (b_k XOR b_{k-1})
标定 k3→200（实测 199-205）、k1→240（实测 240）✓

10 个 batch 的 delta bit 0 秩 = 0  ⇒ 200 T
5 个 batch（0,1,5,7,11）秩 = 15   ⇒ 240 T
5 words × 8 products = 40 = 实测差 ✓
```

**⇒ 这条解释得干净：那 5 个贵，是因为它们的表不是「coded-word table」。**

## 四、能不能把那 5 个也 coded：它试了，不行

```
batch 1 强制翻位（每列约 480 位，占 40% 行，共 2,392 次）
e2: 0.0200 → 0.425（翻完）→ 0.209（80 轮重拟后）   限制 0.020
```
**⇒ 差 10 倍。必须从拟合开始就带 coding 约束（word-level fit），不能在现有表上补。**

## 五、改进的收益上限

```
每个 coded batch  −40 T/pass = −80 T = −0.62% chem 成本 ≈ +0.07 score
四个（1,5,7,11）  ≈ +0.28 score
batch 0 同理（b0 XOR 0）
```

**⇒ 就算全做到，也就 +0.28。那是三题里 chem 的权重决定的。**

## 六、最佳已验证 chem 又降了一点

```
public_r9 原版                    244,309,441
public_r9 + maoxin123 loader 11    244,271,481   （checkpoint 04）
```

**⇒ 降 37,960，0.016%。是它换那个 238/239 Toffoli 的 loader 得到的。**

## 七、所以现在的状态

```
loader 门级   3,225 个 CCX 穷举，0 可删
表            唯一杠杆，但要 word-level 重新拟合
收益上限      +0.28 score（全部 5 个 coded）
最佳件        244,271,481（public_r9 + maoxin loader 11）
```
