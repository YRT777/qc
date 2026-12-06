"""Reproducible bounded D79 generator build; no official tests or submission.

Inputs: pinned builder580.zip extracted preserving repository-relative paths
into work/repo, and unchanged host libraries copied to its pinned locations.
Output: work/trials/NAME/{candidate.kmb,receipt.json,configs,logs}.
"""
import hashlib
import json
import lzma
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE / 'work/repo'
KIT = HERE.parents[1]
sys.path.insert(0, str(KIT))
from src.job_control import job_resources

def sha(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def main():
    name, mode = sys.argv[1:]
    assert name.replace('_', '').isalnum()
    work = HERE / 'work/trials' / name
    work.mkdir(parents=True, exist_ok=False)
    scratch = work / 'scratch'
    scratch.mkdir()
    cfg_path = ROOT / 'experiments/dqi/iterations/580_dqi_piece_stack/trials/dqi580_013_replay_config.json'
    assert sha(cfg_path) == '87d390174c0d4899cc66515c07efb064656830123d2fc59134242445b737662e'
    cfg = json.loads(cfg_path.read_text())
    cfg['name'] = name
    cfg['parameters']['output'] = os.path.relpath(work / 'cache/backbone', ROOT)
    env = dict(os.environ, Q2026_ROOT=str(ROOT), PYTHONDONTWRITEBYTECODE='1',
               PYTHONPATH=str(ROOT), OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
               MKL_NUM_THREADS='1', NUMEXPR_NUM_THREADS='1', MALLOC_ARENA_MAX='1', D79_SCRATCH=str(scratch),
               STAND_IN_TRACKING_EVENTS=str(work / 'tracking_events.jsonl'))
    # Source-generated 612,003,883-byte native-path calibration exceeds the
    # comparator's 588,196,845-byte initial binary. Add measured source-module
    # residency (fixed component peak) before applying the required 50% margin.
    ram_gib = 1.95
    receipt = dict(name=name, mode=mode, cores=2, ram_gib=ram_gib,
                   io_mode='native_path_loader_v1',
                   ram_basis='matching complete trial005 maximum observed source/endpoint peak1.2799720764160156 GiB, rounded upward to1.30 GiB, times1.5 =1.95 GiB; controller adds3 GiB headroom',
                   comparator=dict(Q=890, T_native=359813.468, raw_sha256='8e0bcf4622c2866b7046ffb5c0ae6a234eb0a8fc4ce2e5f3de8103e7ad681b4e'),
                   inherited_retention_seed=20261112, steps=[])
    receipt['program_sha256'] = {p.name: sha(p) for p in sorted(HERE.glob('*.py'))}
    snapshot = work / 'programs'
    snapshot.mkdir()
    for p in sorted(HERE.glob('*.py')):
        shutil.copyfile(p, snapshot / p.name)
    (work / 'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    start = time.monotonic()
    def call(kind, config):
        target = work / (kind + '_config.json')
        target.write_text(json.dumps(config, indent=2) + '\n')
        argv = [sys.executable, '-B', str(HERE / 'source_child_lowmem_d80.py'), kind, str(target), mode]
        t0 = time.monotonic()
        with (work / (kind + '.log')).open('x') as log:
            proc = subprocess.Popen(argv, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
            print(json.dumps(dict(step=kind, pid=proc.pid)), flush=True)
            code = proc.wait()
        receipt['steps'].append(dict(kind=kind, returncode=code, seconds=time.monotonic()-t0))
        (work / 'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
        if code:
            print((work / (kind + '.log')).read_text(errors='replace')[-5000:])
            raise SystemExit(code)
    def expand(src, dst):
        with lzma.open(src, 'rb') as a, open(dst, 'xb') as b:
            shutil.copyfileobj(a, b, 1 << 24)
        return sha(dst)
    with job_resources('cpu', ram_gib=ram_gib, cores=2, root=KIT, timeout=120):
        env['QC_JOB_SLOT_HELD'] = os.environ['QC_JOB_SLOT_HELD']
        call('source', cfg)
        backbone = work / 'backbone.kmb'
        receipt['backbone_sha256'] = expand(work / 'cache/backbone/dqi.kmb.xz', backbone)
        ep = json.loads(json.dumps(cfg))
        ep['parameters'].update(output=os.path.relpath(work/'cache/final',ROOT),
                                after_retention_source=str(backbone),
                                after_retention_source_sha256=receipt['backbone_sha256'])
        call('endpoint', ep)
        receipt['sha256'] = expand(work / 'cache/final/dqi.kmb.xz', work / 'candidate.kmb')
    receipt['seconds'] = time.monotonic() - start
    if mode == 'control_d79':
        receipt['expected_sha256'] = '8e0bcf4622c2866b7046ffb5c0ae6a234eb0a8fc4ce2e5f3de8103e7ad681b4e'
        receipt['expected_match'] = receipt['sha256'] == receipt['expected_sha256']
    (work / 'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps(receipt, indent=2), flush=True)
    if mode == 'control_d79' and not receipt['expected_match']:
        raise SystemExit('control SHA mismatch')

if __name__ == '__main__':
    main()
