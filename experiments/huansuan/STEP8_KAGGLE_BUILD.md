# 换算式·步骤 8：把生成器搬到 Kaggle 跑

## 一、为什么这么做

**⇒ macOS 上撞死：kickmix.so 是 Linux ELF，而生成器的每层 SHA 自检又不允许替换它。**
**⇒ 生成器本来就是给 Linux 写的。与其在 macOS 上打四层补丁，不如直接搬到它该在的地方。**

## 二、怎么做的

**⇒ 不用重传 12.7 MB：数据集 `dziyanavalenta/q2026-v156-dqi-generator` 是公开的，直接挂载。**

**⇒ 任务：`rogersjohnson/qcc-build-dqi-v156`（私有脚本 kernel）**
```
输入：/kaggle/input/**/dqi_source_targz.bin（自动查找）
动作：解包 → python -B build.py out（cwd 在 dqi_source 里）
输出：out/dqi.kmb + 它的 sha256
判据：哈希是否等于 1abd01dedaeaad13194426261b221691268e7b88b53c5817eaf8e8d45c5e2912
```
**⇒ 全部原生环境，不改任何文件，所有 SHA 自检原生通过。**

## 三、这一步的意义

**⇒ 通了 ⇒ 我们有了能自主编译 dqi 的能力（分支 C 打通）。**
**⇒ 之后任何算法改动（比如 A2 的无逆 BM）都能变成真的 .kmb，而不是纸上算数。**
**⇒ 不通 ⇒ 说明 v156 这条线只能靠别人发，换算式实际无法落地。**

**⇒ 顺带：如果造出来的哈希确实是 1abd01de，那份电路本身就是个没验过的候选，可以直接测分。**

## 四、状态

**⇒ 已推送，状态 RUNNING。**
**⇒ 待跑完取 output，比对哈希。**
