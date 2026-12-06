"""测 dqi 分数对 salt 的敏感度：同一份电路，不同 salt，看 cost 波动多大。"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/verifiers/dqi')
import kickmix as km
import verify_submission_dqi as V

path = '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v28/dqi.kmb'
c = km.Circuit.from_file(path)
spec = V.ProblemSpecDQI.benchmark_instance(num_shots=25600)
print(f'Q={c.num_qubits}')
base = None
for salt in ['', 'a', 'b', 'notebook-verification']:
    res = V.verify(c, spec, salt=salt)
    s = res['score']
    if base is None:
        base = s
    print(f"  salt={salt!r:<24} score={s:>18,.0f}  R={res['repetition_factor']:.4f}  "
          f"T={res['toffoli_count']:,.2f}  vs 第一个 {(s/base-1)*100:+.2f}%", flush=True)
