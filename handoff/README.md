# handoff —— 给外部沙盒的最小可用集

主仓只推文档与代码，数据/电路/二进制被 `.gitignore` 排除。
这个目录是例外：把「跑验证器」所需的最小文件单独放进来，约 684 KB。

## 有什么

```
invsqrt/            官方 invsqrt 验证器（Python，44 KB）
dqi/                官方 dqi 验证器（Python，60 KB）
LICENSE.txt         官方包许可证
invsqrt.kmb         sample_submission 那版（Q=260 T=7,735），只作格式样例
invsqrt_36q.kmb     36 线那版（Q=36，官方验证器 PASS，score 60,145.77）← 这就是要改的那个
chem/               dfthcsos 检查器 + FCIDUMP.gz + 10 个样例电路（59 MB）
chem/public_r9/     公众 chem 件本体（R9/B127/C45/brot7，15 电路，PASS 244.3M，7 MB）
chem/refit_855x/    我们自研的 8.55x 件（R10/C59/brot8，19 电路，392.2M，8 MB）
```

## 没有什么，以及为什么

```
kickmix 的 .so        本机编的是 darwin.so，Linux 跑不了；Linux 版从 PyPI 装
isr_source_targz.bin  ← 已补，见下（2.1 MB，来自 Kaggle 数据集
                      dziyanavalenta/q2026-v155-isr-generator）
dfthcsos 的 FCIDUMP   122 MB，只有 chem 题用
36 线 invsqrt 原件    本地没有；v50 目录也已不在（submissions 只到 v43）
```

## 36 线那件事（已解决）

**⇒ 从 `konradbhopenottaken/qcc-best-task-merge-lb-33-31051` 的 kernel output 里拉的。**
**⇒ `kaggle kernels output <ref> -p <dir>`，144 MB 的 submission.zip 里取 `invsqrt.kmb`，301 KB。**
**⇒ 本地官方验证器复验：PASS，score 60,145.77，Q=36，T=1,764。**

**⇒ 注意：文档里记的 60,566.5 是旧版，这份是更新的，已经到 60,145.77。****

## 怎么用

```bash
python3 handoff/dqi/verify_submission_dqi.py <电路> --format kmx
python3 handoff/invsqrt/verify_submission_invsqrt.py <电路> --format kmx
```

**⇒ dqi 那版已在本机实测：前沿件 PASS，score 3.602e11，单门扰动可抓（0.266 vs 阈值 0.0625）。**


## isr_source_targz.bin（2026-12-07 补）

**⇒ 从 Kaggle 数据集 `dziyanavalenta/q2026-v155-isr-generator` 下载，2.1 MB。**
**⇒ 解开是 7.5 MB 的 tar.gz，里面是 v155 isr 的完整生成器源码（isr_source/repo/...）。**

### 本机试过，建不出来

```
① 包里的 host_provided/kickmix/kickmix.so 是 Linux x86_64 版，macOS 加载不了
② 换成 macOS 版之后，build_only.py 会无限递归复制自己：
   work/official_a/gen/work/official_a/gen/... 直到路径过长
③ build.py 还用了 hashlib.file_digest（Python 3.11+），本机 3.10 没有
```

**⇒ 结论：这个包要在 Linux x86_64 + Python 3.11+ 的环境里建，也就是原来那个沙盒。**
**⇒ macOS 上只能读源码，建不出 kmb。**
