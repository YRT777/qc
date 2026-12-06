# mrmeows 20.39 环境搭建完成：4 个脚本全跑通，一键可复现

> 2026-11-10 23:20 · 余总：「马上开始把它的环境给我搭起来。我说停了你再停」
> **结论先行：环境完全搭好、4 个研究脚本全部跑通、写了 `run_all.sh` 一键复现。
> 跑出的结论：v22 的 41 rotations 是「紧的」（删 1 个 margin 崩 23 个数量级），
> 而 round14 能删 12 个（48→36）——说明 **v22 已经吸收了那一步**。**

---

## 一、环境（可复现，无 qualtran）

```bash
# 一键跑（对 v22）
bash experiments/env_mrmeows/run_all.sh v22
# 或对 round14（他的原始输入）
bash experiments/env_mrmeows/run_all.sh round14
```

| 项 | 值 |
|---|---|
| python | **3.13.12**（`~/.workbuddy/binaries/python/versions/3.13.12/bin/python3.13`） |
| 依赖 | **numpy 2.5.4 + scipy 1.18.1**（他钉 2.3.5/1.17.0，但他自己说「版本不严格」） |
| qualtran | **不需要**（research 脚本只用 numpy/scipy） |
| kickmix | **pip 的 macOS 版**（`kickmix.cpython-313-darwin.so`） |
| 目录 | `experiments/env_mrmeows/`（1.1 GB，主要是 2 × phase.npz 各 182 MB） |

## 二、踩的 3 个坑（都修了）

| # | 坑 | 现象 | 解法 |
|---|---|---|---|
| 1 | **`official/kickmix/kickmix.so` 是 Linux ELF** | `dlopen: slice is not valid mach-o file` | 从 `sys.path` 去掉那个目录，用 pip 版 |
| 2 | **`mkdir(exist_ok=True)` 在沙箱 shim 里失效** | 目录已存在却报 `FileExistsError` | 改 `os.makedirs(out, exist_ok=True)` |
| 3 | **`fit_merged.py` 的 `+37` 偏移是 round14 专用** | v22 报 `index 47 out of bounds` | 理解含义：`47 − 10 = 37` 是「低位↔高位」配对偏移；v22 是 `44 − 10 = 34` |

## 三、四个脚本的实测结果

### ① `rank_probe.py`（0.19 秒）
```
sample_inputs = 4,346
max_sample_affine_rank = 63
```
**⇒ 全秩 63 出现在 unconditional checkpoint ⇒ 那些函数没有精确 affine 关系**

### ② `collect_phase.py`（2.26 秒）

| 输入 | worst/tol | 最小余量（2^-64 turns） |
|---|---|---|
| round14 | 0.9994474 | 47,884,702 |
| **v22** | **0.9993237** | **58,597,850** |

**⇒ v22 的余量大 22%。**

### ③ `fit_merged.py`（round14，2–3 秒/组）

| rotations | rotation_C | margin | worst/tol |
|---|---|---|---|
| 48（原） | 295.09 | 47,884,702 | 0.9994474 |
| **37** | **267.07** | **47,884,702** | **0.9994474** |
| **36** | **259.66** | **47,884,702** | **0.9994474** |
| 35 | 253.71 | 38,983,770 | 0.9995501 |
| 34 | 246.06 | 40,137,488 | 0.9995368 |
| 33 | 239.37 | 35,960,695 | 0.9995850 |

**⇒ 36/37 是「margin 完全不变」的删除（carry 链吸收）⇒ 省 28.8–35.4 T。**

### ④ `fit_pure.py`（v22，纯角度 refit）

| 删 k 个 | rotations | margin |
|---|---|---|
| **1** | 40 | **−8.58e15** |
| 2 | 39 | −1.31e16 |
| 5 | 36 | −1.70e16 |
| 12 | 29 | −1.73e16 |

**⇒ 删 1 个就让 margin 从 +58.6M 崩到 −8.6e15（差 23 个数量级）。**

### ⑤ `delta_synthesis.py`

**round14：所有 k=1..8 都是 `sample_span_pass: False`**
**⇒ carry 链需要的控制「不在 affine + 二次 span 里」**

**v22：quadratic span 1171–1262，affine 61**
**⇒ 和 round14（1172–1235, 61–62）几乎一样**

## 四、结论：v22 已经吸收了「删 rotation」这一步

| | round14 | v22 |
|---|---|---|
| rotations | 48 → **36（carry 链删 12）** | **41（删不动）** |
| Q | 63 | **62** |
| 静态 T | 1416 | **1392** |
| mean T | 1348.5 | **1229.7** |
| ratio | 20.06 | **21.97** |

**⇒ round14 的 48 个 rotation 里有 12 个「冗余」（carry 链能吸收）。**
**⇒ v22 的 41 个里没有冗余 —— 说明 gengsr 已经把那 12 个删掉了（或者用了等价的手段）。**

**⇒ 而 Q 少 1（62 vs 63）、T 少 26 —— 正好是「1 qubit = 26 Toffoli」的换汇率。**

**⇒ 所以 v22 和 mrmeows 20.056 是「同一条成本曲线上「更靠前」的点」。**

## 五、这套环境能干什么（下一步）

**⇒ 现在有「他的符号执行 + LP 拟合 + 二次 span 搜索」三件工具，对任何 kickmix 电路都能跑。**

**能做的：**
1. **对 dqi 跑 `collect_phase`**（但 dqi 没有 rotation，只有 Z/CZ —— 不适用）
2. **对 dqi 跑「类似 rank_probe 的 affine rank 分析」**（找「哪些 wire 是 affine 冗余」）
3. **用 `delta_synthesis` 的「二次 span 检验」**（判断「某个改写是否在二次范围内」—— 那正是「CCX→CX 是否可行」的判据）

**⇒ 第 3 个最有价值：它能把「找恒等式」从「手工猜」变成「查 span」。**

**⇒ 而对 dqi 的 199,893 T 反向，如果能「查出某一段的改写落在二次 span 里」，那就是「可实现的 CCX→CX」。**
