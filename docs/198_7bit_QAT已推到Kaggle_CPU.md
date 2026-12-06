# 7-bit QAT 已推到 Kaggle（CPU，不用 GPU）

> 2026-11-07 16:25 ｜ 本机不再跑任何重计算

---

## 一、结论：不需要 GPU

**qat.py 的 `dev = torch.device("cpu")`，实测本机 3000 步 = 12 分 51 秒。**

**Kaggle CPU（4 核 16 GB）估计 5-10 分钟 → 远低于 9h 上限 → CPU 足够。**

**⇒ 所以「没有「触发「GPU 纪律（docs/197）→ 没「用「任何「GPU 额度。

---

## 二、已推送（notebook 内嵌全部代码和数据）

```
URL: https://www.kaggle.com/code/rogersjohnson/qcc-qat7-brot7-v3
enable_gpu: False
enable_internet: False
competition_sources: google-verifiable-quantum-circuit-compilation
notebook 大小: 755 KB
```

**内嵌内容：**
- `qat.py`（8,236 字符）
- `dft_eval.py`（3,462 字符）
- `refit_input_tiny.npz`（0.55 MB → base64 739K 字符）

**⇒ 本机「不「跑「任何「重计算，只「等「Kaggle 的「输出。

---

## 三、推的过程中踩的 4 个坑（都值得记）

| # | 坑 | 现象 | 解法 |
|---|---|---|---|
| 1 | **Kaggle username 记错** | 400 Bad Request | 从 `~/.kaggle/kaggle.json` 读到是 `rogersjohnson`（不是 yrt9999） |
| 2 | **dataset create 403** | `Dataset url's dataset slugs are all null` | 放弃 dataset，改内嵌 |
| 3 | **notebook 太大** | 2.48 MB / 1.49 MB 都 400；755 KB 成功 | **limit 约 1 MB** |
| 4 | **精简 npz 的 key** | — | 去掉 qat.py 不用的 `angle_words`/`H1_I`/`Hsym_lower`（1.85 → 1.11 MB） |
| 5 | **float32 转换** | — | U/W 转 float32（1.11 → 0.55 MB），λ 从 46.89276 变 46.892763（差 3e-6，可忽略） |

**关键数字：**
```
notebook 大小限制 ≈ 1 MB（755 KB 过，1.49 MB 不过）
npz 精简：1.85 → 1.11 → 0.55 MB（float32）
精度验证：float32 的 λ 与 float64 差 3e-6 << 8-bit 量化精度 4e-3
```

---

## 四、Kaggle notebook 里的执行

```python
QCC_VERIFIERS = /kaggle/input/.../verifiers   # 用 competition 的 verifier（含 128MB FCIDUMP）
!cd /kaggle/working && python qat.py refit_input.npz qat7_out.npz --brot 7 --steps 3000
```

**判据：`verifier-math check` 的 error_1/error_2 ≤ 18.5 mHa 且 `OK`。**

**参考：8-bit 的 qat.py metric 是 e1=55 mHa（verifier 是 19.99），所以 7-bit 要 e1 ≤ 55 才算和 8-bit 等价。**

---

## 五、本机的角色（纪律）

**从现在起，本机只做：**
- 写/改 notebook
- `kaggle kernels push`（几秒）
- 读 Kaggle 的输出（几十 KB）
- 算 cost（`operation_statistics`，秒级）

**不跑：torch 训练、大批量仿真、重编译全部 19 个 circuit。**

---

## 六、第 126 条认知

**「Kaggle notebook 的 1 MB 限制，逼出「精简数据」的习惯」：**

```
第一次：2.48 MB（全量 npz）→ 400
第二次：1.49 MB（去 angle_words）→ 400
第三次：0.755 MB（float32）→ 成功

⇒ 而「「每「一次「都要「验证「精度「（λ 从 46.89276 → 46.892763，差 3e-6）
⇒ 而「「关键「是「「知道「哪些「数据「不「需要」（angle_words「对「qat「无用）
```

**⇒ 这「和「「算「T「的「账「一样：先「分清「「必须”和「「可「省」，再「动手。
