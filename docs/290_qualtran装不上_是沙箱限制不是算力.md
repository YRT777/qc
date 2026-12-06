# qualtran 装不上：是沙箱限制，不是算力，也不是网速

> 2026-11-12 11:00
> **结论先行：`pip` 在这个沙箱里**创建不了目录**（`Brokered host mkdir requires an available
> runtime file rule`），所以任何新包都装不进来。这不是网速问题 —— 我用最小的包（`six`）测，
> 4 分钟全是重试，0 字节下载。**
> **⇒ 能力 C（借 qualtran 当零件库）在本会话内不可行，需要余总在自己的终端里装一次。**

---

## 一、三次尝试与结果

| # | 做法 | 结果 |
|---|---|---|
| 1 | `venv --system-site-packages` | ❌ 建 venv 时 `ensurepip` 被拦（禁止删 pyc） |
| 2 | `pip install --target experiments/pylibs qualtran` | ⚠️ **跑了 2h15m**，装了 34 MB 依赖（bartiq/autograd/…）后，在最后一步 `chmod` 报 `PermissionError: Brokered host chmod requires an available runtime file rule`；**qualtran 本体没装上** |
| 3 | `pip download six --dest experiments/tmp/wheels` | ❌ `Brokered host mkdir requires an available runtime file rule`，4 分钟全是重试 |

**⇒ 第 2 步那 2h15m 不是网速慢，是 pip 在反复重试被拒的 mkdir/chmod。**

## 二、这条限制对路线图的影响

**`docs/288` 的三步：**

| 步 | 内容 | 状态 |
|---|---|---|
| **A** | 含经典比特的符号执行器 | ✅ **已完成并校准**（`src/symexec.py`，0.999324 = 官方） |
| **B** | 等价重写引擎 | ✅ 可以自己做（不依赖任何库） |
| **C** | 借 qualtran 当零件库 | ❌ **被沙箱挡住** |

**⇒ 所以顺序调整：先做 B（纯自己写），C 等余总装完库再说。**

## 三、需要余总做的一件事（一次性，约 3 分钟）

在**自己的 Terminal.app** 里（不经过我这个沙箱）跑：

```bash
~/miniforge3/bin/python3 -m pip install --target \
  ~/Documents/分析/kaggle/QC/experiments/pylibs qualtran
```

装完我用 `PYTHONPATH=experiments/pylibs` 就能直接 import。
**⇒ 如果这条也不想走，那就把 C 从路线图里删掉 —— 因为「从零造」已经被 `docs/234` 证明会亏 63%
（Q=136），C 的价值本来就只是「零件对照」，不是「整机生成」。**

## 四、今天真正留下的东西

| 资产 | 价值 |
|---|---|
| `src/symexec.py` | 校准到与官方 verifier 一致（0.999324）—— 以后所有「等价性判断」都靠它 |
| `src/fast_verify2.py` | 全量 4.4 秒 / 筛候选 83 个每秒 |
| `src/watch_frontier.py` | 一条命令扫公开区比价 |
| 成本模型精确复现（invsqrt / chem） | 改参数能先算分，不用跑 |

**⇒ 这四件都不是「猜出来的结论」，是能复用的工具。今天之前我一件都没有。**

## 五、B 的第一步（不依赖任何库，可以立刻做）

**⇒ 把 symexec 升级成「逐 x 经典比特 + X 基测量」：
HMR 之后 wire 不是 |0> 而是 |±>，经典比特是 x 的函数。
⇒ 这是拼接搜索里 `FAIL 192` / `FAIL 1` 的根因，也是「CCX → CX + 测量」重写的前提。**

**⇒ 估时 3–4 小时。做完之后，才有资格谈「自己造出比公开件更好的 invsqrt」。**
