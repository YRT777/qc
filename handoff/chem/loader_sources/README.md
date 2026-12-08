# loader-building 代码：四处来源，拿到两处，三处拿不到

## 拿到的

```
maoxin224/qcc-33-625-3-224-ccx-chemistry-loader.ipynb    492 KB，7 cell / 3 代码
maoxin4022/qcc-28-24-4-022-toffoli-chemistry-loaders.ipynb  806 KB，12 cell / 6 代码
```

**⇒ 两个都不是生成器，是重打包：**
- 224 版：注释写明「重建全部 18 个提交文件，逐个 SHA-256 校验」，输入同样挂 `aaronflouro/vqcc-33-62172-bundle`（invsqrt 19ac00a3、14 个未改 loader、基表），它只换一个 loader。
- 4022 版：更老的 4,022 Toffoli 版，同样从 `/kaggle/input` 取料重拼。

## 拿不到的

**① goodpjw2008 的「Shorter Chemistry Loaders」旧版**
```
kaggle kernels pull goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-40544  ⇒ 404
```
**⇒ 他已改名成 `qcc-past-the-one-norm-kink-lb-33-62521`（就是 handoff/chem/goodpjw_src 里那份）。**
**⇒ 旧 title 下的历史版本（dead words / word descent）拉不到，Kaggle 只保留当前版本。**

**② `Accelerator/quantum-circuit-compilation-clean`**
```
git ls-remote  ⇒ Authentication failed
curl -I        ⇒ HTTP/2 404
```
**⇒ 仓库不存在。截图里那条地址是错的，或者已被删/改私有。**

**③ `syed3000/vqcc-quantum-circuit-portfolio`**
```
kaggle datasets files  ⇒ 403 Forbidden
```
**⇒ 无权限。要么是私有数据集，要么当前账号未接受其条款。**

## 所以「loader-building 代码」这件事的实情

**⇒ 四路来源里，真正从头造 loader 的代码一路都没有出现在公开渠道。**
**⇒ goodpjw2008 和 maoxin123 都在做同一件事：拿 Aaron Flouro 的 bundle 当底，换其中一两个 loader，重拟权重，重打包。**
**⇒ Aaron 的 bundle 本身只有 `submission_zip.bin`（78 MB）+ NOTICE，无源码。**

**⇒ 想改那 5 个 240 T 的电路，只能逆向，没有现成生成器可读。**

## 溯源结论（对 552 那轮的补充）

**⇒ 那个 agent 说「loader-building code 在 goodpjw2008 的 notebook 里」——这个判断错了。**
**⇒ 它那里只有权重，电路是 Aaron 的。**
