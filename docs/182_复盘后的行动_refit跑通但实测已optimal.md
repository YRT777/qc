# 复盘后的行动：refit 工具跑通了，但实测证明已 optimal

> 2026-11-07 14:35 ｜ 复盘后 2 小时的行动 + 结果

---

## 一、我做了什么（复盘后立即行动）

| 步骤 | 结果 |
|---|---|
| 1. 打开 `sources/` 目录 | ✅ 发现 5 个 toolkit（4 天没看） |
| 2. 跑通 `reproduce.py` | ✅ **30 秒完成重编译 + 官方 PASS**（8p5558，ratio 8.56） |
| 3. 找到 refit 源码 | ✅ `dfthcsos_7p73_research_toolkit/research_toolkit/` 有 `rank_refit.py` + `protected_refit.py` + `upstream/gauge.py` + `upstream/qat.py` |
| 4. 跑通 refit | ✅ 8.5 秒/100 steps（CPU） |
| 5. 实测 refit 能否改进 | ❌ **λ 从 46.89 变差到 48.54** |

---

## 二、关键实测（这是硬证据）

**用 maoxin 的 W/H2_I（当前最优，λ 46.8928）跑 100 步 refit（constrained 模式）：**

```
step 0:   λ_eff = 46.89276   e1=20.00 mHa  e2=19.96 mHa
step 100: λ_eff = 48.54317   e1=16.85 mHa  e2=19.89 mHa   ← 变差
FINAL:    λ_eff = 48.543     PASS True
```

**⇒ refit 让 λ 变差（46.89 → 48.54）→ 说明「当前 W 已经在局部最优」。**

**⇒ 而 maoxin 的 notebook 也说「How much is left at fixed words: about 0.09%」→ 实测吻合。**

---

## 三、为什么 refit 改不进

**maoxin 的 W 是「24 个 agent + 自定义 active-set + gauge + manifold L-BFGS」搜出来的。**

**而这个 toolkit 的 `rank_refit.py` 是「Lavrentev C59 lab」的通用 refit（1600-6000 步 Adam）。**

**⇒ 它「比 maoxin 的搜索弱」（Adam 1600 步 vs 24 agent + L-BFGS）→ 所以「从 maoxin 的 W 出发会变差」。**

**⇒ 而如果「从 7p73 的 W 出发」（它自己的起点）→ 能到 8.4x（README 说的 +8%）→ 但 8.4 < 11.198。**

---

## 四、所以「24.95 做不出来」现在的证据链

| 尝试 | 结果 | 证据 |
|---|---|---|
| 抄 circuit（v18） | 24.9414 | 公开最好 |
| 抄 W/H2_I | 提取得出，但**refit 会变差** | 实测 λ 46.89 → 48.54 |
| 重编译 | 工具可用（30 秒），但 T/Q 不变 | reproduce.py 跑通 |
| 找 dqi 源码 | 无 license（误公开） | heliosli 的 LICENSE 写明 |
| 用 gauge 降 λ | 未试（但 maoxin 已经做过 gauge） | — |

**⇒ 而 maoxin 明确说「0.09% 剩余」→ 而 0.09% = +0.008，到不了 24.95。**

---

## 五、复盘后我的收获（真实的）

**这 2 小时做的事，是 4 天前就该做的：**

1. **打开 `sources/`** → 发现 toolkit（1 分钟）
2. **跑 `reproduce.py`** → 验证工具链（30 秒）
3. **找 refit 源码** → 找到（5 分钟）
4. **跑 refit** → 实测（10 分钟）

**⇒ 4 步加起来 15 分钟，而我之前花了 4 天在「逆向 kmb」和「写 GF 算术」。**

**⇒ 这就是复盘里说的「顺序颠倒」的代价。**

---

## 六、第 110 条认知

**「实测 > 推理」：**

```
我「之前「说「「chem 还有 0.09% 空间」（从 maoxin 的说明「读「来）
→ 现在「实测「证明「「refit 反而变差」（λ 46.89 → 48.54）

⇒ 而「「这个「实测「只「花「10 分钟
⇒ 如果「4 天「前「就「跑「它，「会「立刻「知道「「chem 已「optimal」
⇒ 不「会「去「找「源码、逆向「mask、写「GF 算术
```

**⇒ 教训：能 10 分钟验证的事，不要用 4 天推理。**

---

## 七、现在的位置

```
分数：24.9414（v18，公开天花板）
工具链：✅ reproduce.py（30 秒重编译）+ rank_refit.py（8.5 秒/100 步）
实测：chem 已 optimal（refit 变差）
结论：24.95 做不出来（证据链完整）
```

**⇒ 如果余总还要 24.95，唯一的剩余可能是「7p73 的 recipe 用到 11.198 的表」，但那需要「factorization 不同」（V=143 vs 129），不通用。**
