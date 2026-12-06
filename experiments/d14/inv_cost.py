"""直接跑官方 invsqrt 验证器，拿真实的 toffoli 与 score（不估）。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/verifiers/invsqrt')
import numpy as np
import kickmix as km
import verify_submission_invsqrt as V

path = sys.argv[1] if len(sys.argv) > 1 else '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v28/invsqrt.kmb'
c = km.Circuit.from_file(path)
base = V.ProblemSpecInvSqrt.for_n_p(10)
spec = V.ProblemSpecInvSqrt(width=base.width, max_x=int(sys.argv[2]) if len(sys.argv) > 2 else 200000,
                            beta=base.beta, precision_bits=base.precision_bits,
                            shots_per_x=1, system_qubits=base.system_qubits)
res = V.verify(c, spec)
for k, v in res.items():
    if k in ('status', 'score', 'num_qubits', 'toffoli_count', 'rotation_t_count',
             'worst_error_over_tolerance', 'mean_toffoli_count', 'repetition_factor'):
        print(f'  {k}: {v}')
