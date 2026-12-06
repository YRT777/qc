# T1 已建成：dqi 逐阶段画像（工具 + 结果 + 金标准验收）

> `src/dqi_stages.py` —— 通过未修改的 Anthropic 生成器 `build()` 读 `b.phase_summary()`。
> **金标准：README 的 9 个阶段 Toffoli，实测 9/9 全部吻合，总数 442,397。**

## 一、工具用法

```bash
python3 src/dqi_stages.py
```

依赖：`anthropic_repo/tasks/dqi-reed-solomon/circuits/discovered/circuit.py` + `anthropic_repo/uncompute`。
**不需要 kickmix，也不需要网络。**

## 二、验收结果（✅ 通过）

```
总 Toffoli = 442,397（认证 442,397）
全局 peak_qubits = 1837  落在阶段 euclid/R

阶段               T(实测)  T(README)   占比    局部峰值
  bm              141,071    141,071   31.9%    1813
  monicize          1,583      1,583    0.4%    1793
  omega            15,246     15,246    3.4%    1758
  euclid           44,470     44,470   10.1%    1837
  sweep            92,552     92,552   20.9%    1806
  euclid_inv       44,470     44,470   10.1%    1837
  omega_restore    15,246     15,246    3.4%    1758
  unmonicize        1,583      1,583    0.4%    1793
  reverse          86,176     86,176   19.5%    1813
```

## 三、新发现（README 没写的）

**① `bm` 段的局部峰值 = **1,813**，只比 `euclid` 的 1,837 少 **24**。**
**⇒ 「只砍 euclid」对压 Q 没用——压到 1813 之后立刻被 `bm` 顶住。**

**② 局部峰值排序：`euclid`/`euclid_inv` 1837 > `bm`/`reverse` 1813 > `sweep` 1806 > `monicize` 1793 > `omega` 1758。**

**⇒ 整个流水线的 Q 都在 1,758–1,837 之间，非常平坦。
⇒ 说明工作区是**全程常驻**的，不是某一阶段临时要的。
⇒ 这与「49 根 ancilla 全程活跃」的实测完全一致。**

**③ 想压 Q 必须同时降 `bm` 和 `euclid`，而 `bm` 占 T 的 31.9%、`reverse` 又占 19.5%——
动 `bm` 就要动 `reverse`，合计 51.4% 的 T 都要重写。**

## 四、这个工具能继续做什么

| 用途 | 怎么做 |
|---|---|
| 试参数变体 | 改 `constants.json` 的 `bm_windows` / `psi_windows`，重跑 `build()` 看 T/peak |
| 定位成本异常 | 逐轮（`bm/r14` 这种粒度）看哪一轮的 T 突然变大 |
| 对比移植版 | 我们的 889/383k 是 jday 重写的，没有 phase marks；**但可以用「T 总量 + Q 峰值」反推他压掉了哪部分** |

**⇒ 局限：生成器产出的是 1837/442k 的原版，**比我们的 889/383k 差**。
⇒ 所以它不能直接产出更好的电路，只能用来**理解**和**试参数**。**
