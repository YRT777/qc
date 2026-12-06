#!/usr/bin/env python3
"""Rebuild the source-built DQI circuit d80_006_virtual_compact (sha256 1abd01de...) from repository files (DQI 767).

Usage:  Q2026_ROOT=<repository root> python -B build_only.py NAME
Writes build/out/NAME/dqi.kmb and exits 0 only if its sha256 is 1abd01de...; scratch goes to build/work/NAME/.

Recipe, in a private kit tree:
  1. the parent generator sources (experiments/dqi/iterations/767_dqi_d79_release/d79_source/) and this candidate's sources
     (.../d80_source/), copied unchanged;
  2. bootstrap_d80.py checks the parent files by hash and prepares the pinned source archives;
  3. the frozen program snapshot evidence/programs/d80_006_virtual_compact/ is copied in;
  4. build_lowmem_d80.py NAME transpose11_scalar_leaf_loan_compact generates the circuit and runs both retention fits.
Inputs, all source code or source archives, with no circuit file:
  - the DQI 580 builder source archive (builder580.zip, sha 403c478a...): Syed Asad Ali's v12 DQI builder (Apache-2.0)
    plus the Quantum 2026 builder rules and piece stack;
  - the leader team's published DQI generator modules (leader_dqi_gen_2026-11-20.zip, sha 09fe50cf...; team ThemBones,
    Apache-2.0);
  - Atakan Aldemir's public source bundle (atakan_release.zip, sha 649d398b..., Apache-2.0).
The three zips are git-ignored inputs under .cache/dqi767_inputs/. The host kickmix.so and four small src/ files (job control, runtime, scoring) are copied into the kit.
"""
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
REPO = Path(os.environ.get('Q2026_ROOT') or PKG.parents[5]).resolve()
LANE = 'experiments/dqi/iterations/767_dqi_d79_release'
ZIPS = {'builder580.zip': '403c478abed582a188d0745a7953198b9e4e958dfe835067b8f6f8c359b86f23',
        'leader_dqi_gen_2026-11-20.zip': '09fe50cf2d14971df75584c8bbdb4af5f6af769f01e41945855b7b39f8954642',
        'atakan_release.zip': '649d398b24cbc3ee897c7283fa67a436fb39dd2465533725d6af086d894b9b28'}
EXPECTED = '1abd01dedaeaad13194426261b221691268e7b88b53c5817eaf8e8d45c5e2912'
KIT_FILES = ['host_provided/kickmix/kickmix.so', 'src/__init__.py', 'src/runtime.py', 'src/job_control.py',
             'src/scoring.py']


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 24), b''):
            h.update(block)
    return h.hexdigest()


def main():
    name = sys.argv[1]
    out, work = PKG / 'out' / name, PKG / 'work' / name
    if out.exists() or work.exists():
        raise SystemExit(f'fresh build name required: {name}')
    kit = work / 'kit'
    old = kit / 'gpt-answers/d79_dqi_leader_combine'
    new = kit / 'gpt-answers/d80_dqi_d79_continue'
    shutil.copytree(REPO / LANE / 'd79_source', old, ignore=shutil.ignore_patterns('work', '__pycache__'))
    shutil.copytree(REPO / LANE / 'd80_source', new, ignore=shutil.ignore_patterns('work', '__pycache__'))
    # Copy (not link) exactly the repository files the build reads, so the traced build records each one.
    for kit_file in KIT_FILES:
        target = kit / kit_file
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / kit_file, target)
    for folder in (old, new):
        (folder / 'inputs').mkdir(exist_ok=True)
        for zname, digest in ZIPS.items():
            source = REPO / '.cache/dqi767_inputs' / zname
            if sha(source) != digest:
                raise SystemExit(f'input sha256 differs: {source}')
            shutil.copyfile(source, folder / 'inputs' / zname)
    env = dict(os.environ, PYTHONPATH=str(kit), OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1',
               PYTHONDONTWRITEBYTECODE='1')
    rel = 'gpt-answers/d80_dqi_d79_continue'
    subprocess.run([sys.executable, '-B', f'{rel}/bootstrap_d80.py'], cwd=kit, env=env, check=True)
    for program in (new / 'evidence/programs/d80_006_virtual_compact').glob('*.py'):
        shutil.copyfile(program, new / program.name)
    subprocess.run([sys.executable, '-B', f'{rel}/build_lowmem_d80.py', name, 'transpose11_scalar_leaf_loan_compact'],
                   cwd=kit, env=env, check=True)
    candidate = new / 'work/trials' / name / 'candidate.kmb'
    digest = sha(candidate)
    if digest != EXPECTED:
        raise SystemExit(f'payload sha256 {digest} != {EXPECTED}')
    out.mkdir(parents=True)
    os.replace(candidate, out / 'dqi.kmb')
    print(f'{out / "dqi.kmb"} {digest}')


if __name__ == '__main__':
    main()
