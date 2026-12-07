"""19 电路全重放 + byte-identical 校验。

用 toolkit 的 19 份证书 + refit_855x 的真表，在沙盒确定性重建全部 19 个电路，
对照 handoff 里的 19 个 kmb 的 sha256。这是「沙盒可复现整个件」的证据链。
"""
import sys, json, hashlib, time
from pathlib import Path
import numpy as np, kickmix as km

TOOLKIT = Path('/tmp/qc_git4/experiments/chem_refit/toolkit')
KMB_DIR = Path('/tmp/qc_git4/handoff/chem/refit_855x/circuits')
NPZ = Path('/tmp/qc_git4/handoff/chem/refit_855x/submission.npz')
OUT = Path('/tmp/rebuilt_j4')
sys.path.insert(0, str(TOOLKIT / 'compiler'))

fr = json.load(open(TOOLKIT / 'family_report.json'))
with np.load(NPZ, allow_pickle=False) as z:
    words = z['angle_words'].copy()

from certificate_rebuild import rebuild_component

OUT.mkdir(parents=True, exist_ok=True)
rows = []
t0 = time.time()
for item in fr['components']:
    k = item['batch']
    cert = json.load(open(TOOLKIT / 'certificates' / f'plan_{k}.json'))
    circuit, delta, stats = rebuild_component(words, k, cert)
    path = OUT / f'angle_k_{k}.kmb'
    circuit.to_file(path, format='kmb')
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    ok = got == item['sha256']
    rows.append((k, stats['T'], circuit.num_qubits, ok))
    print(f'batch {k:2d}: T={stats["T"]:3d} Q={circuit.num_qubits}  byte-identical={ok}', flush=True)
print()
print(f'19/19 重放完成，用时 {time.time()-t0:.0f}s；byte-identical: {sum(1 for r in rows if r[3])}/19')
print(f'T_per_pass = {sum(r[1] for r in rows)}（toolkit 记录 5224）')
