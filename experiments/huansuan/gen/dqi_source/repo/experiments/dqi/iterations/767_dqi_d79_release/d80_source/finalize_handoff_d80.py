"""Hash the retained D80 handoff and mark reporting complete; no research run.

Writes only the owned directory. Retention roles are proposals for coordinator
review; this script deletes nothing and changes no selected release.
"""
import hashlib
import json
import resource
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1]
sys.path.insert(0, str(KIT))
from src.job_control import job_resources


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    summaries = [json.loads(p.read_text()) for p in (HERE/'evidence/trials').glob('*/summary.json')]
    passing = [r for r in summaries if r['passes']]
    best = min(passing, key=lambda r: r['diagnostic']['complete_cost_ratio'])
    name = best['trial']
    assert name == 'd80_006_virtual_compact'
    receipt = json.loads((HERE/'evidence/trials'/name/'receipt.json').read_text())
    assert len(receipt['steps']) == 2 and all(r['returncode'] == 0 for r in receipt['steps'])
    assert best['native']['shots'] == 4096
    assert best['native']['Q'] <= 890
    assert best['native']['value_failures'] == best['native']['phase_failures'] == 0
    artifacts = []

    def artifact(path, role, reason, expected=None):
        assert path.resolve().is_relative_to(HERE)
        actual = sha(path)
        if expected is not None:
            assert actual == expected, path
        rel = str(path.relative_to(HERE))
        artifacts.append(dict(artifact_id=rel, path=rel, role=role, reason=reason,
                              bytes=path.stat().st_size, sha256=actual))

    # Metadata hashing uses less memory than the measured 0.190529-GiB
    # component process; reuse its conservative 0.4-GiB one-core declaration.
    with job_resources('cpu', ram_gib=0.4, cores=1, root=KIT, timeout=120):
        for filename, expected in receipt['program_sha256'].items():
            assert sha(HERE/'evidence/programs'/name/filename) == expected, filename
        for row in passing:
            root = HERE/'work/trials'/row['trial']
            role = 'candidate' if row['trial'] == name else 'fallback'
            why = 'best complete checked D80 result' if role == 'candidate' else 'earlier complete checked D80 fallback'
            artifact(root/'candidate.kmb', role, why, row['raw_sha256'])
            artifact(root/'cache/final/dqi.kmb.xz', role, why+'; lossless compressed primary')
            for stage in ('backbone', 'final'):
                for p in sorted((root/'cache'/stage).glob('*.pkl')):
                    artifact(p, 'reusable_fit', 'unchanged inherited fit state at fixed seed20261112')
            if role == 'candidate':
                for p in sorted((root/'cache/backbone').glob('*.xz')):
                    artifact(p, 'continuation', 'self-generated best-build checkpoint for exact continuation')
        inputs = json.loads((HERE/'input_manifest.json').read_text())['inputs']
        for row in inputs:
            if row['role'] in ('builder580', 'leader', 'atakan_transport', 'frozen_v150_source'):
                artifact(HERE/row['path'], 'accepted_input', row['role'], row['sha256'])
        host = dict(kickmix_so=sha(KIT/'host_provided/kickmix/kickmix.so'), v143=sha(KIT/'dqi_v143.kmb'))
        assert host['kickmix_so'] == 'c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'
        assert host['v143'] == '35dda44ffb6f5c43b79c15556a41b042d172659e350f9f68c0d63384dee176e4'

    now = datetime.now(timezone.utc).isoformat()
    work_bytes = sum(p.stat().st_size for p in (HERE/'work').rglob('*') if p.is_file())
    assert work_bytes < 12*(1<<30), work_bytes
    manifest = dict(updated_utc=now, best_complete=name,
        raw_sha256=best['raw_sha256'], proposed_retention=artifacts,
        retention_status='proposed; coordinator confirmation required; nothing deleted by this script',
        exact_launch_programs_verified=len(receipt['program_sha256']),
        read_only_control_hashes=host, owned_work_bytes=work_bytes, owned_work_budget_bytes=12*(1<<30),
        audit_peak_ram_gib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1<<20),
        scope='metadata and artifact integrity only; no new scientific trial, official check, package or release')
    (HERE/'artifact_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    conclusion = dict(task='DQI', chat='D80', status='ready_for_review', outcome='verified_improvement',
        result=best, result_path='gpt-answers/d80_dqi_d79_continue/report.md',
        reproduction_path='gpt-answers/d80_dqi_d79_continue/REPRODUCE.md',
        stopping_reason='practical chat working-length boundary after continuing past trial005 to checked trial006',
        next_construction='complete fixed-seed all-column noncompact border build to test fit interaction; then explicit paired n=8/7 payload ABI',
        retention=[{k:r[k] for k in ('artifact_id','role','reason')} for r in artifacts],
        precision='native mean T is the prescribed checker output rounded to0.001; all bill and total estimates are diagnostic',
        official_runs=0, workers_launched=0, packaging=False, submissions=False,
        source_delivery_gaps=['The full tracking CLI is absent; inherited reviewed stand-in records local plans/events.',
            'Large payloads and fit states remain in the owned workspace; Git holds source/text and their hash manifest.',
            'A second fresh matching full build, independent source audit and official confirmation are not claimed.'],
        updated_utc=now)
    (HERE/'conclusion.json').write_text(json.dumps(conclusion, indent=2)+'\n')
    iteration = json.loads((HERE/'iteration.json').read_text())
    iteration.update(status='ready_for_review', stopping_reason=conclusion['stopping_reason'],
                     retention_manifest='gpt-answers/d80_dqi_d79_continue/artifact_manifest.json',
                     updated_utc=now)
    (HERE/'iteration.json').write_text(json.dumps(iteration, indent=2)+'\n')
    print(json.dumps(dict(status='ready_for_review', best_complete=name,
        mean_T=best['native']['mean_T'], mean_T_saved=best['diagnostic']['mean_T_saved'],
        programs_verified=len(receipt['program_sha256']), artifacts_hashed=len(artifacts),
        owned_work_gib=work_bytes/(1<<30), host_hashes_match=True)))


if __name__ == '__main__':
    main()
