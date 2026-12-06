# 接链第二天：mrmeows 的 chem toolkit 在 Mac 上跑通，完全复现 8.556

> 2026-11-05 22:55 ｜ 42（11-01）已确认源码存在，今天是**第一次跑通**（不是第一次发现）
> ⚠️ 勘误（见 docs/134 E4）：「缺 W → angle_words」= 42 早就写的「缺 THC 分解生成器」，同一件事

---

## 一、P1（routing 减半）失败，但失败得有信息

**提取 aligned_route 段后看清：**

```
@enter:aligned_route: CSWAP 6,240
@exit:aligned_route:  CX 2.38M + CZ 47,904 + CCX 18,235 + SWAP 5,214

CCX 链：
  CCX q72 q73 q22
  CCX q22 q74 q21     ← q22 立刻被当控制
  CCX q21 q75 q20
```

**⇒ 这是「进位链」（carry chain），不是「冗余路由」—— 删了就错。**

**⇒ P1 的假设（routing 可减半）不成立。**

---

## 二、按新铁律换方案 → 找到真正的可改起点

**换到 chem（有源码的唯一任务），找到了 mrmeows 的完整 toolkit：**

```
sources/dfthcsos_8p5558_complete_with_compiler/dfthcsos_verified_8p555840/
  reproduce.py                    ← 复现 + 官方验证
  compiler/
    certificate_rebuild.py        ← rebuild_family / rebuild_component(words,...)
    rank_parity.py                ← canonical_gauge / decode / plan / build
    streamed_native.py / overlap_native.py / audit_affine_hmr.py / native_checks.py
  runtime/dfthcsos/scoreinfra/
    dfthc_math.py                 ← _exact_lambda_eff / evaluate_dfthc_angle_words
    costs_prepare.py / circuits.py / reference.py
  dfthcsos/                       ← 19 个 angle_k.kmb + submission.npz
  verification/                   ← 官方验证输出
```

---

## 三、跑通了（关键）

**平台问题：** `reproduce.py` pin 的是 Linux 的 `kickmix.cpython-312-x86_64-linux-gnu.so`，Mac 上直接跑报 `Incorrect native Kickmix binary`。

**绕法：** 跳过 `reproduce.py` 的 pin 检查，直接 import `certificate_rebuild`，让它用**我们的 macOS kickmix**（`kickmix.cpython-313-darwin.so`）。

**结果：**

```
✓ certificate_rebuild 导入成功
✓ rebuild_family 成功，产出 20 个文件
✓ 官方验证器：PASS
   score 392,199,879.9076627
   lambda_eff 47.499307239911865
   toffoli 19,520
   qubits 423
⇒ 与 README 的 392,199,880 / 47.499307 / 19,520 / 423 一字不差
```

**⇒ 这是第一次「跑通」这个闭环（42/11-01 已确认源码存在，但当时没跑；见 docs/134 E4）。**

---

## 四、数学链路（已确认存在）

| 环节 | 函数 | 在哪 |
|---|---|---|
| W → λ | `_exact_lambda_eff(eigenvalues, w_b_rho_c)` | `dfthc_math.py` |
| angle_words → 重建误差 | `evaluate_dfthc_angle_words(angle_words, w_b_rho_c)` | `dfthc_math.py` |
| words + gate → 电路 | `rebuild_component(words, batch, certificate)` | `certificate_rebuild.py` |
| words 的规范形式 | `canonical_gauge(words, edges, brot)` / `decode` | `rank_parity.py` |
| **W → angle_words** | **❌ 缺（README 说 fit 结果已固化，未随包发布）** | — |

---

## 五、这个起点值多少（诚实算账）

**toolkit 的 8.556 vs 我们用的 11.03：**

```
toolkit:  λ 47.499, T 19,520, Q 423 → cost 392.2M → ratio 8.556
alexchilton（我们在用）: λ 46.943, T 15,181, Q 427 → cost 304.3M → ratio 11.03
```

**⇒ toolkit 的 λ 更差（47.5 vs 46.9）、T 更差（19,520 vs 15,181）→ 不能直接用。**

**但它有两个「可改的东西」：**
1. **`dfthc_math.py` 的 λ 数学**（如果能拿到 W → words 的转换，就能自己 fit 更低的 λ）
2. **`compiler/` 的装载电路生成**（如果能把它的装载技术用到更低的 T）

**算一下「如果 λ 降到 45 + T 优化到 15,000」：**

```
cost = 45 × 15,000 × 423 = 285.5M → ratio 11.75（比 11.03 好 6.5%）
⇒ GM +2.1% → 24.787 → 25.3
```

**⇒ 有空间，但需要「补上 W → words 那一环」。**

---

## 六、明天三步（具体、可验证）

| # | 动作 | 验证标准 |
|---|---|---|
| 1 | **找「W → angle_words」的定义**（在 `runtime/dfthcsos/` 其他文件、或 `dfthc` 上游库、或论文附录） | 能找到「从 W 算角」的公式 |
| 2 | **手动调 W 的尺度/分布，用 `_exact_lambda_eff` 看 λ 怎么变** | λ 能降到 < 46 |
| 3 | **如果 λ 降了，再用 words 重建电路 + 验证** | PASS 且 error < 20 mHa |

**⇒ 如果不走这条，就用 `compiler/` 的装载技术去对齐「T 15,181 → 更低」。**

---

## 七、第 64 条认知

**「平台不匹配」不是「做不到」，是「换个入口」：**

```
reproduce.py 的 pin 检查 → Linux .so → Mac 跑不了
但真正的功能在 certificate_rebuild.rebuild_family → 直接用我们的 kickmix → 跑通
```

**⇒ 今天从「P1 失败」到「toolkit 跑通」，靠的就是「换入口」而不是「重写」。**
