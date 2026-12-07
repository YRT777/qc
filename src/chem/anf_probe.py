"""用真表量 ANF 结构：每电路的非零 ANF 项数 → 8.55x 编译器的压缩比。

8.55x 件: 19 电路 × 275 CCX = 5224/pass；ANF 项数是「朴素实现」的口径。
R 形状外推就是拿这个结构按行数缩放 —— 不再拿 λ 反算（543 的批评）。
"""
import sys, numpy as np, importlib.util
sys.path.insert(0, '/tmp/qc_git4/experiments/chem_refit/toolkit/compiler')
spec = importlib.util.spec_from_file_location('rank_parity', '/tmp/qc_git4/experiments/chem_refit/toolkit/compiler/rank_parity.py')
rp = importlib.util.module_from_spec(spec); spec.loader.exec_module(rp)

z = np.load('/tmp/qc_git4/handoff/chem/refit_855x/submission.npz', allow_pickle=False)
words = z['angle_words']
brot, J = 8, 4
K = 19
batches = [np.zeros((words.shape[0], J), dtype=words.dtype) for _ in range(K)]
for j in range(K):  # 零填充：75 词装进 ceil(75/4)=19 个 4 词批（末批 3 词 + 0）
    w = words[:, j*J:(j+1)*J]
    batches[j][:, :w.shape[1]] = w
deltas, prev = [], None
for j in range(K):
    b = batches[j]
    d = b.copy() if prev is None else b ^ prev
    deltas.append(d); prev = b

tot_terms = []
for k, d in enumerate(deltas):
    ac = rp.coefficients(d, brot, 4)
    tensor = ac[1:,1:,:]
    tot_terms.append(int((tensor != 0).sum()))
print('每电路 ANF 非零项数:', tot_terms)
print('总和:', sum(tot_terms), 'vs 实测 CCX/pass = 5224 ⇒ 压缩比', round(sum(tot_terms)/5224, 1))
