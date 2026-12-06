# DF-THC 化学块的结构（chem 任务的骨架）

> 来源：`data/raw/verifiers/dfthcsos/verify.py` 的 docstring（约 300 行，极详细）
> + `anthropic_repo/tasks/chemistry-fe2s2/README.md`

## 一、分解与提交物

- 分解：`(U, W, H2_I, H1_I, Hsym_lower, tree_edges, angle_words)`
- 电路：15 个 `angle_k_*.kmb`（每个负责 5 个 Givens 边，75 边 / 5 = 15）
- `(R,B,C) = W.shape` —— **这就是成本模型的输入**（我们是 (8,143,44)）

## 二、成本公式（精确）

```
T_total = angles(2 × 单遍) + inner_state_prep(R,B,C) + givens(2(N-1)(2β-1)) + outer_state_prep(R,C,N)
Q_total = persistent + max(outer_temp, inner_temp, angles_temp)
score   = λ_eff × T_total × Q_total
```

**⇒ 只有 `angles` 一项由电路决定（55%）；其余三项由 (R,B,C,N,β) 锁死。**

## 三、三项误差（硬门槛）

| 量 | 定义 | 阈值 |
|---|---|---|
| `error_1` | 一体项残差 `‖Σ λ_j v_j v_jᵀ − h1'‖_F` | ≤ 20 mHa |
| `error_2` | 二体项 Frobenius 残差 | ≤ 20 mHa |
| `E_gap` | `E_upper − E_SOS` | > 3.914898 |
| `Λ` | LCU 一范数 | > 49.0 |

**⇒ `E_gap` 的余量只有 1.8e-7（贴墙），`error_2` = 19.9998/20。**

## 四、λ 的定义

```
λ_eff = sqrt(E_gap · (2Λ − E_gap))
Λ = Σ|λ_j| + 1/4 Σ_{ρc} (|w_B| + Σ_b |w_b|)²
```

**⇒ λ 是 (angle_words, W, S, β, ref) 的联合函数 ⇒ 改 λ 必须改 words ⇒ 必须重生成 loader。**

## 五、loader 成本与表行数的关系（2026-11-16 补）

```
行数      = R × B + 76          （R 个旋转 × B 个基 + 76 个轨道）
T_angles  = 2 × 15 × (行数/4.5) ≈ 6.67 × 行数      （实测校准：1220 行 ⇒ 8,140）
T_total   = T_angles + T_na
```
**⇒ 小 R ⇒ 表短 ⇒ loader 便宜，但 C 变大 ⇒ inner 变贵。
⇒ 扫 26 个 (R,B,C)：谷底在 (8,143,44)，行数 1,220，T=14,799。**

| (R,B,C) | 行数 | T_ang | T_na | T 总 |
|---|---:|---:|---:|---:|
| **(8,143,44)** | 1,220 | 8,137 | 6,662 | **14,799** |
| (9,143,39) | 1,363 | 9,091 | 6,653 | 15,744 |
| (6,144,127) | 940 | 6,270 | 11,428 | 17,698 |
