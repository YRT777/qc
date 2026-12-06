# 写了 trace 工具：动态分析的第一步

> 2026-11-06 09:20 ｜ 突破信息壁垒的方法

---

## 一、为什么换方法

**静态读 kmb 已经失败两次：**
1. wire 生命周期分析 → 全部全程活跃（看不出语义）
2. gf_iadd 区间分析 → 只有 X 门（看错了层）

**⇒ 根本原因：kmb 是编译产物，只有 wire 编号，没有语义。**

---

## 二、新方法：动态 trace（跑电路看数据流）

**写了 `experiments/trace_kmb.py`：**

```python
def trace(path, snapshot_at_tags=True, max_ops=None, input_bits=None)
    """跑电路，在每个 INFO_TAG 处 dump 所有 wire 的值"""
```

**支持的操作（X 基语义）：**
| op | 语义 |
|---|---|
| X q | v[q] ^= 1 |
| CX a b | v[b] ^= v[a] |
| CCX a b t | v[t] ^= v[a] & v[b] |
| SWAP a b | 交换 |
| R / CZ / HMR | 忽略（不改 X 基值） |

**⇒ 这能「看到每个阶段哪些 wire 装什么」，从而破解：**
1. **Q 的 in-place**（哪个 wire 从 S 变成 σ）
2. **sweep 的算法**（哪些 S 被读、出什么）

---

## 三、第一次跑：输入全 0 → 什么都没看到

```
Q=891, 跑的 op=2,000,000, 快照=1 个
@enter:mask_projection: 0 个非零
```

**原因：输入全 0，XOR/AND 电路输出全 0。**

**⇒ 必须设「非零输入」（比如 q0=1）才能看到传播。**

---

## 四、正在跑全量（5800 万 op）

**后台跑 `trace(path)` 全量，预计 10-30 分钟（Python 解释 5800 万 op）。**

**跑完会生成 `trace_summary.json`：每个 INFO_TAG 的非零 wire 数 + 前 20 个 wire。**

**⇒ 有了这个，就能看到：**
- 每个阶段（mask_projection / initial / extract / inverse24 / inverse12 / ... / sweep）
- 各阶段的 wire 分布（哪段装 S、哪段装 σ）

---

## 五、下一步（跑完后）

1. **对比「输入全 0」vs「输入 q0=1」的快照差异** → 知道 q0 传播到哪
2. **找「σ 出现」的时刻** → 推断 in-place 的覆盖点
3. **找「sweep 读的 wire」** → 推断 898 次乘法的算法

**⇒ 如果成功，两个信息壁垒都可能破。**

---

## 六、第 97 条认知

**「静态读不懂，就动态跑」：**

```
静态：kmb 是编译产物，wire 编号无语义 → 读不出数据流
动态：跑起来，在每个阶段 dump wire → 数据流显形

⇒ 这是「逆向编译产物」的标准方法（binary 无源码 → 跑起来看行为）
```

**⇒ 而我之前一直在「静态读」，浪费了 2 小时。**
