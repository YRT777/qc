# 01 · chem loader 换构造（尝试用 8.5558 编译器当参照）

> 2026-11-15 23:10
> **结论：在第 4 关（便宜检验）被否掉。编译器在 batch=5 时需要 347 个 qubit，合同只给 128
> ⇒ 它和 maoxin 的构造根本不是一类东西，不能当参照改进。**

---

## 1. 查重
- `ARCHIVE/02_封锁清单.md` C1–C9：公开件已最优、换 (R,B,C)、家族 verify、loader 无冗余、ANF/ESOP 差 345 倍、树剪枝差 4.5 倍、双团法差 80 倍、λ 上限、npz 必须配套
- `docs/297`：chem 全部 14,840 T 都有依据
- `docs/319`：AND 数符合 1220/2^lowbits，lowbits 权衡已最优
- **⇒ 结论：loader 本身造过多次；唯一没试的是「拿别人的编译器当参照」**

## 2. 参照物
- **可运行的参照实现**：`data/raw/public_parts/nov10c/.../compiler/rank_parity.py`
  - `coefficients(delta,brot,lowbits)`：padding → 双轴 Möbius → 系数张量
  - `factor_matrix(columns)`：贪心二进制基，返回 rank
  - `plan(...)`：格雷码穷举输出方向的异或混合，取 `Σ(rank+1)//2` 最小
  - `build(...)`：出电路
- **已知数字**：batch=2 / lowbits=4 ⇒ `toffoli_count=272`、`untransformed_paired_products=112`
- **我方金标准**：maoxin 的 15 个 loader，合计 **4,038 T**（每个 269）

## 3. 判据
- 成功 = 用编译器生成 batch=5 的 loader，**总 T < 4,038**
- 判定工具：`rank_parity.py` 的 `toffoli_count` + 官方 `verify.py`
- 预算：30 分钟

## 4. 便宜检验（先做）——**这一关就死了**
```
lowbits=1 / 2 / 3，batch=5 全部报：
  ValueError: cache layout needs 347 qubits
```

**⇒ 编译器在 batch=5 时需要 **347 个 qubit**；合同给的角度工作区只有 128（`Q=124+max(tmp)` 里 angles 的份额）。
⇒ maoxin 用 **128 个 qubit / 269 T** 做到了同一件事。**

**⇒ 结论：两者构造不同（编译器用大量 clean ancilla 换 T；maoxin 用极少 qubit 做多级共享）。
⇒ 编译器**不是** maoxin 的超集，不能拿它改进。**

## 5. 顺带确认的机制（有价值，记下来）
- AND 数 = `Σ over 输出基向量 (rank+1)//2`
- `plan` 的格雷码搜索在 `lowbits=2`（L=4）时**只有 15 个掩码 ⇒ 穷尽**
- **⇒ 混合那一步没有优化空间；低bits 权衡也已经最优（lowbits=2→305，3→304，实测 269）**

## 6. 教训
- **「有可运行的参照」不等于「参照适用于这个问题」** —— 还要满足同一个资源约束（这里 Q≤128）。
  **⇒ 门 2 应该加一条：参照必须满足同一资源约束，否则它解的是另一个问题。**
- 便宜检验救了一次：跑一次就报 347 qubit，比读 `build()` 的 500 行代码快得多。

## 7. 归档
- 加入封锁清单：**是**（C11：编译器需要 347 qubit，与 maoxin 构造不同源）
