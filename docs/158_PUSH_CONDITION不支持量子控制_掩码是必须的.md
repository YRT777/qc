# 技术发现：PUSH_CONDITION 不吃量子控制，HMR 又是 X 基测量 —— 掩码是必须的

> 2026-11-05 23:27 ｜ 一个花了 20 分钟才发现的语言限制

---

## 一、我试了什么

**想把「B = σ」的 420 个掩码 CCX（420 T）换成 PUSH_CONDITION（0 T）：**

```python
bb.push_cond(cond)          # cond 是量子 wire
    for i,k: bb.cx(sig_old[i][k], Bw[i][k])
bb.pop_cond()
```

**T 确实降了 432（1,465 → 1,033）✓**

**但 b 全错（轮 0：got 0x1，want 0x94c）→ 条件内的 CX 根本没执行。**

---

## 二、根因

**kickmix 的 `PUSH_CONDITION if bX` 要求 `bX` 是「经典比特」，不是量子 wire。**

**而我的 `cond` 是量子态（`nz & c2` 的 AND 结果）。**

**⇒ 传进去被静默忽略（或者条件永假）→ CX 没执行。**

---

## 三、能不能「测量 cond 变成经典比特」

**试过：用 `HMR` 测 cond。**

**但 kickmix 的 `HMR` = Hadamard + Measure + Reset，是 **X 基测量**。**

```
对计算基态 |0> 做 HMR：
  H|0> = |+>  →  测 X  →  随机得 ±1
⇒ 结果随机，不是 cond 的值

对 |1> 同理，也是随机
```

**⇒ HMR 不能用来「读出计算基的值」。**

**⇒ 而 kickmix 没有「普通 Z 基测量」的语法（只有 HMR）。**

**⇒ 所以「测量 cond 变成经典比特」这条路也走不通。**

---

## 四、结论：432 T/轮 是必须的

| 方案 | T | 可行性 |
|---|---|---|
| **掩码（cond & σ_old，420 CCX）** | **432** | ✅ 已验证（全对） |
| PUSH_CONDITION（量子控制） | 0 | ❌ 语法不支持 |
| 测量 cond + PUSH_CONDITION | 0 | ❌ HMR 是 X 基，随机 |
| Toffoli 门（CCX 就是掩码） | 432 | 同上 |

**⇒ 掩码是唯一可行的方案，432 T/轮 的代价不可避免（在 kickmix 里）。**

---

## 五、那 Anthropic 的 dqi 怎么做的

**它的 phase 里有 `bm/r00` 到 `bm/r69`，每轮 T 从 83 增到 3,024。**

**它的「条件」用的是 `PUSH_CONDITION`（从主流程代码看）→ 所以它一定用了「经典比特」。**

**⇒ 它可能用了「另一种测量」（普通 Z 基）→ 而 kickmix 的 HMR 是 X 基**

**⇒ 或者它根本不用「条件拷贝 B = σ」，而用「别的结构」（比如「B 是 σ 的引用」而不是副本）。**

**⚠️ 这一点需要以后查 Anthropic 的代码（第 4 层 builder 的 PUSH_CONDITION 实现）。**

---

## 六、回滚

**回到 `bm_round_seq.py`（掩码版，T = 1,465-1,870，全对）。**

**放弃 `bm_round_opt.py`（T 低但错）。**

---

## 七、第 88 条认知

**「语言限制要先查，不要先写」：**

```
我假设 PUSH_CONDITION 能吃量子控制 → 写了 20 分钟 → 发现不吃
我假设 HMR 是普通测量 → 试了 → 发现是 X 基

⇒ 教训：用「不熟悉的语法」前，先用「最小 case」验证语义
（比如：PUSH_CONDITION if 量子wire + X 门，看 X 有没有执行）
```

**⇒ 这个 20 分钟如果先花 2 分钟写最小 case，就不会浪费。**
