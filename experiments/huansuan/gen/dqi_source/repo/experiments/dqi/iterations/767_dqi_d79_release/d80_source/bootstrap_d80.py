"""Copy hash-verified D79 source only into D80, then prepare pinned archives.

An existing /workspace/q kit is reused after exact host and control hash checks.
No compiled circuit is a generator input. Never writes into the D79 directory.
Credits: the lineage starting from Syed Asad Ali; Ertuğrul Özer; Areeb Ali;
Atakan Aldemir; Danish Ali / ThemBones / R81-DQI-FOLD.
"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'd79_dqi_leader_combine'
names = ['build_d79.py', 'source_child_d79.py', 'hooks_d79.py',
         'tensor_borders_d79.py', 'wide_tensor_d79.py', 'source_shear_d79.py',
         'v150_parts_d79.py', 'test_leader_core_d79.py', 'check_gap_core_d79.py',
         'prepare_inputs_d79.py', 'record_trial_d79.py', 'input_manifest.json']
pins = {r['name']: r for r in json.loads((HERE/'evidence/d79_root_manifest.json').read_text())['files']}
copied = []
for name in names:
    data = (OLD/name).read_bytes()
    git_sha = hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
    assert git_sha == pins[name]['sha'], name
    target = HERE/name
    if not target.exists():
        target.write_bytes(data)
    else:
        assert target.read_bytes() == data, name
    copied.append({'path': name, 'git_blob_sha': git_sha, 'sha256': hashlib.sha256(data).hexdigest()})
manifest = json.loads((HERE/'input_manifest.json').read_text())
for row in manifest['inputs']:
    if row['role'] not in ('builder580', 'leader', 'frozen_v150_source', 'atakan_transport'):
        continue
    source, target = OLD/row['path'], HERE/row['path']
    assert hashlib.sha256(source.read_bytes()).hexdigest() == row['sha256']
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        shutil.copy2(source, target)
    else:
        assert hashlib.sha256(target.read_bytes()).hexdigest() == row['sha256']
(HERE/'evidence/bootstrap.json').write_text(json.dumps({'source_commit': '132dc214a422175df04ae001aa13379208e8990e', 'copied': copied}, indent=2)+'\n')
subprocess.run([sys.executable, '-B', str(HERE/'prepare_inputs_d79.py')], check=True)
