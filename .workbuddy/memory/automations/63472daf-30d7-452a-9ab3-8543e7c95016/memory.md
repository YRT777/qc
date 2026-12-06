# 晚间巡检 · 执行记忆

## 2026-11-22（首次运行，21:30）

- **结果**：有提升，已提交 **v37**（13:37 UTC / 21:37 北京，PENDING）。
- **来源包**：`rdaccel/qcc-33-13877-bundle-leotang09`（11-22 13:08 更新）。
- **三题**：invsqrt 与基线同哈希（不换）；dqi 306.444e9（−0.93%）；chem 251.692e6（−1.08%）。
- **预测组合** ≈33.03（基线 v36 = 32.81093）。
- 文档：`docs/403_daily_scan_20261122_晚.md`；台账已回填 v34–v37；`experiments/daily_scan/seen.json` 已建（首次，含 13 个包）。
- **流程经验（下次照做）**：
  1. 先比 sha256，同哈希直接跳过 verifier。
  2. rdaccel 类包解压会把 `dfthcsos/` 拍平，需按 `MANIFEST.sha256` 重建目录再跑 chem。
  3. dqi 全量 ~1m50s、chem ~2min，可每包都跑；invsqrt 用 `--max-x 30000` 约 2s。
  4. 打包必须 `submission.zip`，`zipfile`+ZIP_DEFLATED，体积 ~78MB。
  5. 下载到 `/tmp/daily_*`，跑完删（本次 596MB，磁盘只剩 3GB，删后 4.4GB）。
- **待办（下次优先）**：拉 notebook `goodpjw2008/qcc-3-t-phase-fold-table-refit-lb-33-14394` v10 的 kernel 输出（33.14394 的来源，未做成 dataset）；v37 出分后把 seen.json 基线更新为 v37。
