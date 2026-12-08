# 公众 chem 件（R=9 / B=127 / C=45 / brot=7）

来源：goodpjw2008 的公开 notebook `qcc-shorter-chemistry-loaders-lb-33-40544` 的输出，Apache 2.0。
用 `kaggle kernels output goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-40544 -p <dir>` 取得。

## 内容

```
submission.npz               U (9,127,76)  W (9,127,45)  H2_I (9,45)  angle_words (1219,75)
circuits/angle_k_0..14.kmb   15 个电路，Q=128，T 合计 3,225（每电路 215）
```

## 本地官方验证器实测

```
status        PASS
score         244,309,441
num_qubits    405
toffoli       12,872
lambda_eff    46.864
brot          7        batch_size 5      num_circuits 15
reaction_depth 1434
error_1       0.01999999995999961
error_2       0.019999999961071525
E_gap         3.914898000017274      门槛 3.914898
heuristic     6,422 T / 370 线（persistent 118 + temporary 287）
```

**⇒ 误差预算顶格用满，E_gap 只比门槛高 1.7e-11。**

## 和我们 8.55x 的对比

```
                电路  T/电路  angles×2   heuristic   总计      score
公众 R9          15    215     6,450       6,422      12,872   244,309,441
我们 8.55x       19    275    10,448       9,072      19,520   392,199,880
⇒ 差 60%
```

## 怎么用

```bash
# 需要 FCIDUMP 与 fixed_shifts
gunzip -k ../FeMoCo76o113e.fcidump.gz && cp ../FeMoCo76o113e.fixed_shifts.npz ../dfthcsos/
cp circuits/*.kmb submission.npz /tmp/run/ && \
PYTHONPATH=.. python3 ../dfthcsos/verify.py /tmp/run
```
