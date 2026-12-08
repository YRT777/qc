# goodpjw2008 的 notebook 源码（不是电路生成器）

来源：`kaggle kernels pull goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62521`
（原名 `qcc-shorter-chemistry-loaders-lb-33-40544`，已改名；旧 slug 拉不到，404）

## 它是什么

**一个权重重拟 notebook，不是电路生成器。**

cell 3 原文写明了三个输入：
```
Aaron Flouro 的 bundle  aaronflouro/vqcc-33-62172-bundle (submission_zip.bin, sha256 8ad8ecbd...)
  ⇒ invsqrt 19ac00a3、15 个 chemistry loaders、以及它们的表（words/tree/U/weights）
Konrad 的 DQI            konradbhopenottaken/qcc-light-mu-selector-dqi (dqi_3fb3bafb.kmb.xz)
maoxin123 的 loader 11   f4c95d1e，每遍 238 而不是 239 Toffoli，同样的 angle words
```

**⇒ 它自己只贡献「权重 W 和 H2_I」，以「与 Aaron 权重的 float64 位模式 XOR + lzma + base85」内嵌。**

## 所以「生成 public loaders 的代码」在公开渠道没有

**⇒ 查了 Aaron 的 bundle：只有 `submission_zip.bin`（78 MB）+ `NOTICE.txt`，纯产物，无源码。**
**⇒ goodpjw2008 这个 notebook 也不生成电路。**
**⇒ 想要生成器，得逆向 bundle 里的 15 个 kmb —— 那正是我们 handoff/chem/public_r9 里那 15 个。**

## 顺手回它第 1 个问题：那 5 个 240 T 的是哪几个

**⇒ 实测 15 个电路各自的 T：**
```
k0  245    k1  240    k2  205    k3  200    k4  205
k5  240    k6  205    k7  240    k8  205    k9  199
k10 199    k11 239    k12 205    k13 199    k14 199
```
**⇒ 240 附近的是 k0/k1/k5/k7/k11 这 5 个，其余 10 个在 199~205。差 35~46 T。**
**⇒ 它说的「5 个电路需要 240」对得上。**

**⇒ 这 5 个为什么贵，还没查 —— 但入口就在这 5 个 kmb 里，不用等生成器。**

## 文件

```
qcc-past-the-one-norm-kink-lb-33-62521.ipynb   13 个 cell，6 个代码 cell
kernel-metadata.json                            dataset_sources 里列了两个输入
```
