# dqi 的 T 结构分析（T_dqi = 433,785）

> 2026-10-31 02:55 ｜ 九因子表最后一个未试因子的结构分析

---

## §1 七阶段分布（build.json 实测）

| 阶段 | T | 占比 | ops | T/1k_ops |
|---|---|---|---|---|
| mask_projection | 0 | 0% | 2.39M | 0 |
| initial | 0 | 0% | 0.33M | 0 |
| extract | 63,991 | 14.7% | 3.84M | **16.66** |
| synthesis | 32,709 | 7.5% | 5.13M | 6.38 |
| convert_lookahead | 63,446 | 14.6% | 5.03M | 12.62 |
| scan | 44,275 | 10.2% | 23.49M | **1.88** |
| unconvert_lookahead | 65,883 | 15.2% | 5.13M | 12.84 |
| unsynthesis | 41,282 | 9.5% | 5.51M | 7.49 |
| **unextract** | **122,926** | **28.3%** | 8.77M | 14.01 |
| uninitial / restore_masks | 0 | 0% | 0.43M | 0 |

**两个极端**：`extract` 密度最高（16.66 T/千 op），`scan` 最低（1.88，说明几乎全是 Clifford）。

---

## §2 unextract 为什么是 extract 的 1.92 倍

**实测 unextract 段（8,774,317 ops）：**

| 项 | 值 |
|---|---|
| Toffoli | 122,926 |
| HMR | **9,160**（HMR/Toffoli = **0.07**） |
| CCX/CSWAP 目标数 | 122,120 |
| ↳ **目标之后仍被当控制**（需要保留） | **121,501（99.5%）** |
| ↳ 目标之后不再被读（可脏线覆盖） | 619（0.5%） |

**⇒ 与 invsqrt 完全不同**：invsqrt 有 50.2% 的 AND 用 `del_and` 反计算；
这里只有 7%，因为 **99.5% 的目标是「数据」**（syndrome word），写进去必须保留，没有可反计算的东西。

**⇒ HANDOFF 的「Unextract ≈ 2× extract is not a bug」被结构分析证实。**

### 高频结构

| 项 | 数据 |
|---|---|
| `q885` 作为控制 | **7,003 次** |
| `q885` 作为目标 | **6,514 次** |
| 控制对 `(q49, q885)` | **558 次**，q 每隔 **48** 递增 |
| 控制对 `(q97, q885)` | 558 次 |
| ...（q145/q193/q241/q289 各 558 次） | |

**`q 每隔 48 递增` ⇒ 这是「12 个 word（48 比特/word）的批量 XOR」。**
**558 / 48 ≈ 11.6 word。**

**⇒ 不是重复计算，是「一个控制对扇出到多个 word」的必要写入。**
**kickmix 里 CX 免费但 CCX 不免费，每个目标仍需 1 T。**

---

## §3 结论（措辞精确）

| 说法 | 对错 |
|---|---|
| ❌「T_dqi 没有优化空间」 | **错** —— 理论下界未知，可能远低于 433,785 |
| ✅「当前算法（SomeJoint + hengck23 14 轮）下，unextract 的 122,926 T 是必要数据写入」 | **对，已结构分析** |
| ⬜「换算法（重写 Schur 解码器）可能降 T」 | **未验证** —— 需要重写 7 阶段中的某一阶段 |

**HANDOFF 的社区结论**：「unextract 反向需要两条 value chain，每个变体 777 T/轮，所有路线同价」。

**⇒ 降低 T_dqi 需要「换解码算法」，不是「优化当前电路」。这与 `Q_inv` 的处境相同。**

---

## §4 复现命令

```bash
QC=/Users/yurentao/Documents/分析/kaggle/QC
# 1) 导出 kmx（820 MB，7.2 秒）
/Users/yurentao/miniforge3/bin/python3 -c "
import kickmix as km, io
c=km.Circuit.from_file(open('$QC/data/raw/public_parts/hengck23_ds/dqi_iter014.kmb','rb'), format='kmb')
buf=io.StringIO(); c.to_file(buf, format='kmx'); open('/tmp/dqi_iter014.kmx','w').write(buf.getvalue())
"
# 2) 按 build.json 的 cumulative num_ops 切段，统计
#    unextract 段 = 行号 (50851322, 59625639]
```

**注意**：dqi 的 kmx 有 6,005 万行 / 820 MB，流式解析约 19 秒。
