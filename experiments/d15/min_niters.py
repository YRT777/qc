"""测 dqi 参考电路的最小可用 n_iters：造电路 → 存 kmb → 官方验证。

T 对 n_iters 近似线性，所以这一步直接决定成本。
"""
import sys
import subprocess
from pathlib import Path

QC = Path('/Users/yurentao/Documents/分析/kaggle/QC')
sys.path.insert(0, str(QC / 'data/raw/verifiers/dqi'))
import dqi_reference_circuit as R
import kickmix as km

F = km.GF2Field(12)   # 默认 0x1053（真不可约）
N = 70


def build(n_iters, out):
    b = km.CircuitBuilder()
    synd = [b.create_quantum_register(12, f'S{i}') for i in range(N)]
    eb = [b.create_classical_register(12, f'E{j}') for j in range(4095)]
    d = R.ProosAndZalkaDecoder(N, F)
    d.build_syndrome_decoding_mbuc(b, syndromes=synd, error_mbuc=eb, n_iters=n_iters)
    c = b.finish_circuit()
    c.to_file(str(out), format='kmb')
    return c.num_qubits, c.operation_statistics().num_toffoli_like


def verify(path):
    r = subprocess.run(
        [sys.executable, 'verify_submission_dqi.py', str(path), '--salt', 'notebook-verification'],
        cwd=str(QC / 'data/raw/verifiers/dqi'), capture_output=True, text=True, timeout=1700)
    out = r.stdout
    status = 'PASS' if '"PASS"' in out else ('FAIL' if '"FAIL"' in out else '?')
    err = ''
    if status != 'PASS':
        for l in out.split('\n'):
            if '"error"' in l:
                err = l.strip()[:90]
    return status, err


if __name__ == '__main__':
    cands = [int(x) for x in sys.argv[1:]] or [74, 105, 148, 185]
    for ni in cands:
        outp = Path(f'/tmp/ref_{ni}.kmb')
        if not outp.exists():
            q, t = build(ni, outp)
        else:
            c = km.Circuit.from_file(str(outp))
            q, t = c.num_qubits, c.operation_statistics().num_toffoli_like
        print(f'n_iters={ni:>4}  Q={q}  T={t:,}', end='  ', flush=True)
        st, err = verify(outp)
        print(f'{st}  {err}')
