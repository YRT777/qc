# src · 可复用脚本

> 本项目的脚本**不涉及训练**，只有三类：**验证、生成、校验**。

---

## 现有脚本

| 脚本 | 用途 | 依赖 | 状态 |
|---|---|---|---|
| `validate_submission.py` | 校验提交 zip 的结构合规性（官方拒绝条件 1–5、7、8、9、10） | 标准库 + numpy（可选） | ✅ 已用 5 个用例跑通 |
| `submit.py` | **提交器**：自动改名为 `submission.zip` + 打印服务端真实错误 | requests | ✅ 3 次提交全部成功 |
| `setup_local_gpu.sh` | **本机 M1 GPU 环境**：install / check / probe / train | Python 3.13 + jax-graft | ✅ `jax-graft` 跑通，4.3× 加速 |

> 🔴 **提交一律用 `submit.py`，不要直接用 `kaggle competitions submit`。**
> 本赛要求文件名必须是 `submission.zip`，CLI 会把这行错误吞掉只显示 400（踩坑 P16/P17）。

> ⚠️ **本机 GPU 也算 GPU，必须先获余总批准**（含 benchmark / 测速）。

```bash
# 提交（先跑结构校验，再自动改名上传）
$PY $QC/src/submit.py $QC/submissions/sub_xxx.zip -m "v01 ..."

# 只校验 + 改名，不上传
$PY $QC/src/submit.py $QC/submissions/sub_xxx.zip --dry-run

# 本机 GPU（jax-graft）
bash $QC/src/setup_local_gpu.sh check   # 3 秒自检：eigh 前向 + 梯度
bash $QC/src/setup_local_gpu.sh probe   # 200 epoch 测速（约 35 秒）
bash $QC/src/setup_local_gpu.sh train 8 100 40 50000   # 完整训练（约 2.25 小时，需批准）
```

---

## validate_submission.py

### 用法

```bash
PY=/Users/yurentao/miniforge3/bin/python3
SRC=/Users/yurentao/Documents/分析/kaggle/QC/src

# 直接查 zip（会顺带深查 npz 的键）
$PY $SRC/validate_submission.py submission.zip

# 查解压后的目录
$PY $SRC/validate_submission.py data/processed/v01

# 单独指定 npz 位置
$PY $SRC/validate_submission.py submission.zip --npz-dir data/processed/v01/dfthcsos
```

### 退出码

| 码 | 含义 |
|---|---|
| 0 | ✅ 全部通过 |
| 1 | ❌ 有 ERROR（**不要提交**） |
| 2 | ⚠️ 只有 WARN（建议处理） |

### 覆盖的检查项

| # | 检查 | 级别 |
|---|---|---|
| 1 | 是否合法 zip | ERROR |
| 2 | `invsqrt.kmb/.kmx` 存在且**只留一个** | ERROR |
| 3 | `dqi.kmb/.kmx` 存在且只留一个 | ERROR |
| 4 | `dfthcsos/` 目录存在 | ERROR |
| 5 | `angle_k_*` 序号从 0 连续无空洞 | ERROR |
| 6 | `angle_k_N` 不同时存在 `.kmb` 和 `.kmx` | ERROR |
| 7 | `submission.npz` 存在 | ERROR |
| 8 | `submission.npz` 含 6 个必需键 | ERROR |
| 9 | 符号链接 | ERROR |
| 10 | 路径逃逸（`/` 开头或含 `..`） | ERROR |
| 11 | 重复文件 | ERROR |
| 12 | 硬链接（`st_nlink > 1`） | WARN |
| 13 | `__MACOSX/`、`.DS_Store`、`Thumbs.db` | WARN |
| 14 | 根目录/dfthcsos 下的非预期文件 | WARN |
| 15 | npz 有多余键 | WARN |

### 测试用例（已跑通）

| 用例 | 预期 | 实测 |
|---|---|---|
| 正常结构（3 条 angle + 完整 npz） | exit 0 | ✅ exit 0 |
| `angle_k_1` 缺失（序号空洞） | ERROR | ✅ `序号有空洞，缺失：[1]` |
| 缺 `dqi.kmb` | ERROR | ✅ `缺少 dqi.kmb 或 .kmx` |
| `.kmb` 与 `.kmx` 共存 | ERROR | ✅ 明确指出两个文件名 |
| 带 `__MACOSX/` + `.DS_Store` | 3 个 WARN | ✅ exit 2 |

### ❌ 不覆盖（必须另外做）

| 项 | 怎么做 |
|---|---|
| ANGLE 电路宽度 ≤ 128 比特 | 用官方 `verifiers/dfthcsos/scoreinfra/circuits.py` 解析 |
| error_2 / Λ / E_gap | 跑官方 `encode.py` 或 `verify.py` |
| 电路语义正确性 | **必须**跑三个官方 `verify*.py` |
| `invsqrt` 精度 2⁻²⁴ | 官方验证器 |

> 🔴 **本脚本只挡"打包失误"，不挡"算错"。两者都要过才能提交。**

---

## 待补脚本

| # | 脚本 | 用途 | 依赖前置 |
|---|---|---|---|
| 1 | `verify_all.py` | 一次跑三题官方验证器，汇总三个 cost 与预期总分 | 下全 `verifiers/` + 装 kickmix |
| 2 | `pack_submission.py` | 用 `zipfile` 严格按官方结构打包（自动排除垃圾文件、检查链接） | 无 |
| 3 | `report_cost.py` | 输入三个 cost，输出总分与同比率表 | 无（纯算术） |
| 4 | `scan_brot.py` | 封装官方 `encode.py`，批量扫 brot / 树型 / 舍入 | 化学 starter kit |
| 5 | `lb_snapshot.py` | 抓排行榜 → 生成 `00_official/05_排行榜快照_YYYYMMDD.md` | kaggle API |

---

## 常用命令速查

```bash
PY=/Users/yurentao/miniforge3/bin/python3
K=kaggle

# 环境
$PY -c "import kickmix; print(kickmix.__file__)"

# 本地验证（官方脚本，路径以实际下载为准）
cd data/raw
$PY -m verifiers.invsqrt.verify_submission_invsqrt sample_submission/invsqrt.kmb
$PY -m verifiers.dqi.verify_submission_dqi         sample_submission/dqi.kmb
$PY verifiers/dfthcsos/verify.py                   sample_submission/dfthcsos

# 打包（必须命令行，排除 macOS 垃圾）
cd data/processed/v01
zip -r -X ../../../submissions/sub_v01.zip . -x "*.DS_Store" -x "__MACOSX/*"

# 校验
$PY ../../../src/validate_submission.py ../../../submissions/sub_v01.zip

# 提交
$K competitions submit -c google-verifiable-quantum-circuit-compilation \
   -f submissions/sub_v01.zip -m "v01 baseline"

# 查分
$K competitions submissions -c google-verifiable-quantum-circuit-compilation
```
