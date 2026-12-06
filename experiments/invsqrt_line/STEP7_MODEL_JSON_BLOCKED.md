# 找模型表：零件全通，就差那个 JSON

## 一、打通的部分

**⇒ 链缓存：`r31_inv-hyb_model.py /tmp/r31cache chain` 两秒跑完，产出 239 MB 的 chain.npz，覆盖全部 3,133,452 个输入（k, v, d, h）。**
```
chain built in 2 s
inputs 3133452 v max 4095 k max 10
```

**⇒ 电路转 kmx：39Q 的 .kmb 转出 271 KB 文本，`describe` 能读。**
**⇒ 依赖补齐：`r31_inv_hyb_rp_margin.py`、`r31_inv-hyb_model.py`、`invsqrt_lib.py`、`invsqrt_gen_circ.py` 补到同目录后，`describe` 能跑到断言。**

## 二、卡在哪

**⇒ 跑 `describe` 报：**
```
AssertionError: a generic rotation is not a word bit
```
**⇒ 原因是模型表（`m["D"]`，4096 项系数）缺失，word 重建不出来，所以 33 个精细旋转映射不到 word bit。**
**⇒ 用全零占位表不行，这不是格式问题，是内容必需。**

## 三、找了哪些地方（都没有）

| 来源 | 文件数 | 有模型表 |
|---|---:|---|
| `syed3000/vqcc-own-circuit-portfolio` | 只有电路 | 无 |
| `danishlynxthembones/vqcc-thembones-milestone-generators` | 1,676 | 无 |
| `manwithacat/vqcc-apache-public-circuits` | 只有电路 | 无 |
| `mrmeows/qcc-1375-open-circuits` | 旧电路 | 无 |
| `atakanaldemir/qcc-repaired-dqi-native-cache` | dqi 892 比特 | 无（且是老架构） |
| 本地归档 `/tmp/isr` 全盘 | 数千 json | 无 |
| 网络检索 | — | 无结果 |

**⇒ 判断：这份模型表是 Syed 那个 46 线电路发布的一部分，属于「公开电路」侧，而 v155 归档刻意不含公开电路。**

## 四、这条路的价值还在

**⇒ 一旦拿到模型表，13 个变体可以秒级评估，不用每次等 10 分钟构建。**
**⇒ 现在手里已经有的资产：chain.npz（239 MB，全输入）、可跑的 describe 流程、13 个变体命令的用法。**
**⇒ 缺的只有 4096 项的 D 表。它一旦出现（有人在论坛贴、或某个新数据集带），当天就能跑。**
