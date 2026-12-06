"""用 mrmeows 的 rotation_calibration 对 v22 跑「调角度 + 删 rotation」搜索。"""
import os, sys, json, time, importlib.util
os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
import numpy as np
from pathlib import Path

QC = Path('/Users/yurentao/Documents/分析/kaggle/QC')
SRC = QC/'data/raw/public_parts/nov10c/sources/invsqrt_20p032_verified_source/invsqrt_20.032119x_verified/source/baseline'

sys.path.insert(0, str(QC/'data/raw/verifiers/invsqrt'))
import kickmix as km
import verify_submission_invsqrt as IV

# 加载 rotation_calibration
spec_ = importlib.util.spec_from_file_location('RC', SRC/'phase/rotation_calibration.py')
RC = importlib.util.module_from_spec(spec_); spec_.loader.exec_module(RC)

KMB = QC/'submissions/v22/invsqrt.kmb'
c = km.Circuit.from_file(str(KMB))
tmp_kmx = QC/'experiments/calib/v22.kmx'
c.to_file(str(tmp_kmx), format='kmx')
text = tmp_kmx.read_text()
lines, rots = RC.parse_kmx(text)
counted = [j for j,r in enumerate(rots) if r['counted']]
print(f"Q={c.num_qubits} ops={len(c)} rotations={len(rots)} counted(fine)={len(counted)}", flush=True)

prob = IV.ProblemSpecInvSqrt.for_n_p(10)
t0=time.time()
_cnt = {'n': 0}
def _log(s):
    _cnt['n'] += 1
    if _cnt['n'] % 40 == 0:
        print(s, flush=True)
xs, err, tol, bits, Q = RC.collect(km, IV, prob, text, rots, batch=16384, seed=20261023, log=_log)
print(f"collect 完成 {time.time()-t0:.1f}s  bits {bits.shape}", flush=True)

# report（供 cost 估算）
rep = dict(num_qubits=c.num_qubits, toffoli_count=int(c.operation_statistics().num_toffoli_like),
           t_count=1, score=94537.56)
print('report', rep, flush=True)

# rotation_t_count：verifier 的定价（T per rotation at eps）
def rot_t(eps):
    # 与 verifier 一致的 Z_POW 合成 T 计数：0.56*log2(1/eps)+5.3
    import math
    return 0.56*math.log2(1.0/eps) + 5.3

res = RC.search(err, tol, bits, rots, rep, rot_t, max_drop=8, log=print)
print('\n=== 结果 ===')
for r in res:
    print(f"  drop={r['drop']} margin={r['margin']:.6g} est_cost={r['estimate']:,.3f} fitted={r['fitted']}")
best = min([r for r in res if r['estimate']==r['estimate']], key=lambda r: r['estimate'])
print(f"\n最优: drop={best['drop']} margin={best['margin']:.6g} est_cost={best['estimate']:,.3f}")
np.savez(QC/'experiments/calib/v22_calib.npz', err=err, tol=tol, bits=bits,
         deltas=best['deltas'], dropped=np.array(best['dropped'], dtype=np.int64))
print('已存 experiments/calib/v22_calib.npz')
