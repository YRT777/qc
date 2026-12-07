# handoff —— 给外部沙盒的最小可用集

主仓只推文档与代码，数据/电路/二进制被 `.gitignore` 排除。
这个目录是例外：把「跑验证器」所需的最小文件单独放进来，约 684 KB。

## 有什么

```
invsqrt/            官方 invsqrt 验证器（Python，44 KB）
dqi/                官方 dqi 验证器（Python，60 KB）
LICENSE.txt         官方包许可证
invsqrt.kmb         sample_submission 那版（Q=260 T=7,735），只作格式样例，不是最优件
```

## 没有什么，以及为什么

```
kickmix 的 .so        本机编的是 darwin.so，Linux 跑不了；Linux 版从 PyPI 装
isr_source_targz.bin  本地从来没有过，要从 Kaggle 数据集
                      dziyanavalenta/q2026-v155-isr-generator 下（约 2.1 MB）
dfthcsos 的 FCIDUMP   122 MB，只有 chem 题用
36 线 invsqrt 原件    本地没有；v50 目录也已不在（submissions 只到 v43）
```

## 36 线那件事

**⇒ 文档里记的 Q=36 / T=1,762 那份，本地找不到对应文件。**
**⇒ 当时是从临时目录转出来的，临时目录已清。**
**⇒ 所以不要指望从仓库里拿到「v50 用的那份」，得从 Kaggle 提交记录里重新下。**

## 怎么用

```bash
python3 handoff/dqi/verify_submission_dqi.py <电路> --format kmx
python3 handoff/invsqrt/verify_submission_invsqrt.py <电路> --format kmx
```

**⇒ dqi 那版已在本机实测：前沿件 PASS，score 3.602e11，单门扰动可抓（0.266 vs 阈值 0.0625）。**
