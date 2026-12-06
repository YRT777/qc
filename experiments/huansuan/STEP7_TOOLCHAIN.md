# 换算式·步骤 7：工具链找到了，但只能在 Linux 上跑

> 

## 一、找到了完整生成器

**⇒ Kaggle 数据集 `dziyanavalenta/q2026-v156-dqi-generator`（12.7 MB，tar.gz），解开是 149 个文件的完整仓库：**
```
build.py                通用入口：python -B build.py OUTDIR
BUILD.json              构建配置（跑 build_only.py，输出 build/out/{name}/dqi.kmb）
SHA256SUMS              产物校验：dqi.kmb 应为 1abd01de...
repo/.../package_d80/   协调者的交付包，含 RECIPE.json（每个构建文件的 SHA）
repo/host_provided/     比赛的官方文件（含 kickmix.so）
```
**⇒ 血统写明：Syed Asad Ali → Areeb Ali → Ertuğrul Özer → Atakan Aldemir → ThemBones → Q2026。**

**⇒ 重要：它产出的 dqi 哈希是 **1abd01de**，和我们现用的 **b183c793** 不是同一份。也就是说 v156 是个我们没验过的版本。**

## 二、macOS 上四层阻碍（全部实测）

| # | 阻碍 | 报错 |
|---|---|---|
| 1 | 沙盒拦截 `Path.mkdir(exist_ok=True)` | `FileExistsError: EEXIST`（exist_ok 被吞） |
| 2 | Linux 专有 API | `AttributeError: os.sched_getaffinity` |
| 3 | **kickmix 是 Linux ELF** | `slice is not valid mach-o file` |
| 4 | 每层 SHA 自检 | 改了文件，下一层 `assert sha(source)==HOST_SHA` 就拦 |

**⇒ 第 3 和第 4 是死结：kickmix.so 必须是那个 Linux 二进制（哈希固定），但 macOS 加载不了。改文件则哈希不对，不改则加载失败。**

**⇒ 我还试过「sitecustomize 预加载本机 kickmix + 不动文件」，也失败：子进程的 env 是构建脚本自己构造的，`PYTHONPATH` 被丢掉。**

## 三、所以正确做法是搬到 Linux

**⇒ 生成器本来就是给 Kaggle 写的（README 说「Needs Python 3.13 and numpy」）。**
**⇒ 方案：把 12.7 MB 的 tar.gz 传成数据集，开一个 Kaggle notebook 跑 `python -B build.py out`，产出 dqi.kmb 再下载回来验证。**

**⇒ 这条路的好处：**
1. **不必改任何文件，所有 SHA 自检原生通过**
2. **产出的哈希若是 1abd01de，就证明工具链可用 ⇒ 以后任何算法改动都能自己编译**
3. **v156 本身就可能比 b183c793 好，先验一遍是白捡**

## 四、这条路的价值（为什么值得搭）

**⇒ 有了能自主编译的 dqi 工具链，A2（无逆 BM，−10% T）才可能落地。**
**⇒ 没有它，换算式所有分支都只是纸上计算。**

**⇒ 这是我今晚找到的最关键的一件事：不是「算不动」，是「算出来了也没法变成电路」。现在这个瓶颈有解。**
