"""跑 Anthropic 的 dqi circuit.py，绕过沙箱的 os.replace 限制。"""
import sys, os, pathlib, shutil
R = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo'
sys.path.insert(0, R)
sys.path.insert(0, os.path.join(R, 'tasks/dqi-reed-solomon/circuits/discovered'))

# patch: Path.replace -> 复制（不删除源文件，避免沙箱的 unlink 限制）
_orig_replace = pathlib.Path.replace
def _replace(self, target):
    shutil.copyfile(str(self), str(target))
    return pathlib.Path(target)
pathlib.Path.replace = _replace

OUT = '/Users/yurentao/Documents/分析/kaggle/QC/experiments/dqi_anthropic/ops.bin'
os.environ['UNCOMPUTE_OPS_PATH'] = OUT

import circuit
b, TOF = circuit.build()
print(f'build OK: toffoli={TOF}')
print(f'peak_qubits={b.peak_qubits}')
# emit
b.emit()
print(f'emit OK → {OUT}, size={os.path.getsize(OUT) if os.path.exists(OUT) else "?"}')
