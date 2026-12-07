# chem（dfthcsos）交接包

## 有什么

```
dfthcsos/                        官方检查器代码（148 KB，不含 FCIDUMP 与 npz）
FeMoCo76o113e.fcidump.gz         积分文件，gzip 后 41.7 MB（原始 122 MB）
circuits/angle_k_0..9.kmb        样例提交的 10 个电路，共 18 MB
```

## 怎么用

```bash
gunzip -k FeMoCo76o113e.fcidump.gz      # 解出 122 MB，放在 dfthcsos/ 旁边
python3 dfthcsos/verify_submission_dfthcsos.py <提交目录> --circuits circuits/
```

**⇒ 注意：gzip 只是为了过 GitHub 的 100 MB 单文件上限，检查器要的是解压后的原名。**

## 验收口径

```
λ 目标 20 附近，E_gap 余量 3.4e-7
当前 chem 13,108 Toffoli
```

**⇒ 这两条是判死的依据：λ 每丢一份掉 1.8%，而 E_gap 余量只有 3.4e-7。**
**⇒ 详见 docs/472 第二节。**

## 缺什么

```
.py 之外还有 .npz（fixed_shifts），本地有 122 MB 那份的伴生文件；
若检查器报缺 npz，告诉我，我单独补。
```
