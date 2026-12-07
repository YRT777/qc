"""J 对 paired 数的影响（真表实测，不再静态推演）。

plan() 的 naive paired = 224/电路（J=4）；8.55x 两级 cache 优化后 185 + 90 桥 = 275。
J 扫描只跑 J=2/3（J=6/8 的 plan() 太慢，跳过——证书说明里有 max_kernels=32767 的搜索）。
"""
import sys, numpy as np, importlib.util
sys.path.insert(0, '/tmp/qc_git4/experiments/chem_refit/toolkit/compiler')
spec = importlib.util.spec_from_file_location('rank_parity', '/tmp/qc_git4/experiments/chem_refit/toolkit/compiler/rank_parity.py')
rp = importlib.util.module_from_spec(spec); spec.loader.exec_module(rp)
z = np.load('/tmp/qc_git4/handoff/chem/refit_855x/submission.npz', allow_pickle=False)
words = z['angle_words']

def deltas_for(J):
    K = (75 + J - 1)//J
    bts = [np.zeros((words.shape[0], J), dtype=words.dtype) for _ in range(K)]
    for j in range(K):
        w = words[:, j*J:(j+1)*J]
        bts[j][:, :w.shape[1]] = w
    ds, pv = [], None
    for j in range(K):
        b = bts[j]
        d = b.copy() if pv is None else b ^ pv
        ds.append(d); pv = b
    return K, ds

for Jtest in (2, 3):
    K, ds = deltas_for(Jtest)
    total = 0
    for i, d in enumerate(ds):
        sel, ker, info = rp.plan(d, 8, Jtest)
        total += info['untransformed_paired_products']
    est = total * (185/224)
    print(f'J={Jtest}: 电路数 {K}, naive paired 总 {total}, 两级外推 T/pass ≈ {est:.0f}')

print()
print('对照 J=4: 电路数 19, naive 224×19=4256, 两级实测 5224（桥 90×19）')
