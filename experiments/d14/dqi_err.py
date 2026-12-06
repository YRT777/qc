"""小 shot 数跑 dqi 验证器，看失败构成（value vs phase）与 eps_hat。"""
import sys, os, time
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/verifiers/dqi')
import numpy as np
import kickmix as km
import verify_submission_dqi as V

path = sys.argv[1] if len(sys.argv) > 1 else '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v28/dqi.kmb'
shots = int(sys.argv[2]) if len(sys.argv) > 2 else 2048

t0 = time.time()
c = km.Circuit.from_file(path)
print(f'Q={c.num_qubits} T={c.operation_statistics().num_toffoli_like:,} ops={len(c):,}  载入 {time.time()-t0:.1f}s', flush=True)
spec = V.ProblemSpecDQI.benchmark_instance(num_shots=shots)
res = V.verify(c, spec)
keys = ['status', 'score', 'value_errors', 'phase_errors', 'empirical_error_rate',
        'effective_error_rate', 'repetition_factor', 'verified_shots', 'toffoli_count']
for k in keys:
    if k in res:
        v = res[k]
        print(f'  {k}: {v:,.6f}' if isinstance(v, float) else f'  {k}: {v}')
print(f'总耗时 {time.time()-t0:.1f}s')
