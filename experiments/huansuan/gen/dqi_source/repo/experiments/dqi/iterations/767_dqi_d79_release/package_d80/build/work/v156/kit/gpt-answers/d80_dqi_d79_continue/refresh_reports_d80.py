"""Refresh result-first owned reports from complete saved native/fit receipts."""
import json,sys
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent
current,next_action=sys.argv[1:]
summaries=[json.loads(p.read_text()) for p in (HERE/'evidence/trials').glob('*/summary.json')]
passing=[r for r in summaries if r['passes']]
assert passing
best=min(passing,key=lambda r:r['diagnostic']['complete_cost_ratio'])
q,t=best['native']['Q'],best['native']['mean_T'];saved=best['diagnostic']['mean_T_saved']
now=datetime.now(timezone.utc).isoformat()
credits='the lineage starting from Syed Asad Ali; Ertuğrul Özer; Areeb Ali; Atakan Aldemir; Danish Ali / ThemBones / R81-DQI-FOLD.'
table=['| Complete checked circuit | Q | Static T | Native mean T | Value / phase failures | Mean T saved vs D79 |',
       '| --- | ---: | ---: | ---: | --- | ---: |',
       '| Frozen D79 trial010 | 890 | 361,011 | 359,813.468 | 0 / 0 | 0 |']
for r in sorted(summaries,key=lambda r:r['trial']):
    n=r['native'];d=r['diagnostic']
    table.append(f"| {r['trial']} | {n['Q']} | {n['T_static']:,} | {n['mean_T']:,.3f} | {n['value_failures']} / {n['phase_failures']} | {d['mean_T_saved']:,.3f} |")
component=['| Fixed component variant | Round static T | Round mean T | Value / phase / scratch failures |',
           '| --- | ---: | ---: | --- |']
seen=set()
for path in sorted((HERE/'evidence/components').glob('*/gap_result.json')):
    r=json.loads(path.read_text())
    for row in r['rows']:
        if row['mode']!='round' or row['variant'] in seen:continue
        seen.add(row['variant'])
        component.append(f"| {row['variant']} | {row['static_T']:,} | {row['mean_T']:.9f} | {row['value_failures']} / {row['phase_failures']} / {row['scratch_failures']} |")
state=f'''PROGRESS: best complete checked Q{q}/T{t:.3f}, {best['trial']}; saves {saved:.3f} T versus frozen D79, zero value/phase failures on 4096 native shots.

# D80 state

- Branch: d80-dqi-d79-continue-2026-11-20, from D79 head132dc214a422175df04ae001aa13379208e8990e.
- Owned path: gpt-answers/d80_dqi_d79_continue/ only.
- Frozen comparator: D79 trial010, Q890/T359813.468, raw8e0bcf4622c2866b7046ffb5c0ae6a234eb0a8fc4ce2e5f3de8103e7ad681b4e, zero value/phase failures on4096 own native shots.
- Best raw SHA256: {best['raw_sha256']}.
- Best evidence: evidence/trials/{best['trial']}/summary.json. Both inherited fits completed; this is diagnostic evidence, not an official result.
- Current: {current}
- Next: {next_action}
- Runtime: Python3.13.5, numpy2.3.5, scipy1.16.3; numerical libraries use one thread.
- Budget: one full build at a time,2 cores,1.95 GiB reservation (complete measured peak1.279972 GiB, rounded to1.30 GiB, plus50%); components1 core/0.4 GiB (measured maximum0.190529 GiB plus more than50%). The controller adds3 GiB headroom. New artifacts capped at12 GiB.
- No public compiled circuit as a build input; only self-generated intermediate circuits. No workers, officials, packaging, submissions or main writes.
- Seeds: retention20261112; fixed132-case inputs2026112079 and coins2026112080; native149000..149003. No reroll or salt selection.
- Earlier stops: trial001 RAM; trial003 inherited full-pipeline debt count; trial004 RAM. Corrected accounting checks30 physical local debts plus two consumed quantum flag handoffs. Frame8 extension was a measured cost increase and is excluded.
- Exact program versions are preserved in evidence/programs/, with launch hashes in receipts. Primary compressed payloads and fits remain; only hash-verified redundant expansions are retired.

Updated {now}.

Credits: {credits}
'''
(HERE/'STATE.md').write_text(state)
report=f'''# D80 result

**Best complete checked source build: Q{q}, mean executed T{t:,.3f}, zero value and zero phase failures on4,096 native diagnostic shots. Both inherited retention fits completed. Saving versus frozen D79 trial010: {saved:,.3f} T.**

Raw SHA256: **{best['raw_sha256']}**. Mode: `{best['mode']}`. Evidence: [complete summary](evidence/trials/{best['trial']}/summary.json).

{chr(10).join(table)}

## Complete cost and scope

At common reference R={best['diagnostic']['common_R']}, the diagnostic bill is {best['diagnostic']['common_R_bill']:,}, versus339,519,057,991 for D79; ratio {best['diagnostic']['complete_cost_ratio']:.12f}. Common-R bill saving: {best['diagnostic']['common_R_bill_saved']:,}. This is not a measured official R or score. The brief's rough370 T per+0.01 total conversion projects about+{best['diagnostic']['brief_approximate_total_delta']:.6f}. The separate repository local-reference `src.scoring.contribution` delta is {best['diagnostic']['local_reference_contribution_delta']:.12f}; its reference cost is not substituted for Kaggle's.

Each complete row comes from the entire Python generator, both unchanged inherited fits, and the prescribed4,096-shot native command. No public KMB/KMX is a generator input. The endpoint only reads the backbone generated in that same trial. Officials and release confirmation belong to the coordinator.

## Source changes

1. Dispatch the present D68b five-mode transpose at the existing frame11 window, keeping D79's exact shear, source predicates, and phase/debt handoffs. This is a new composition, not reuse of the rejected historical636/574 circuit.
2. Reschedule the scalar leaf around its unnormalized pivot. A120-T conditional two-head scale implements both ordinary and gap maps, retaining both beta contexts and all quotient/flag repayments.
3. In handoff variants, keep frame2's exact zero(B[-1]) flag through the scalar child, whose A[-1] is that same unchanged word. Each direction checks15 physical debts and one consumed quantum handoff; the whole pipeline checks30 and two. No missing measured debt is fabricated.
4. In border variants, commute complete source-only arithmetic with RHS-only border arithmetic, each restoring B. The reciprocal is absent during the border, exposing24 helpers at the same Q890 cap. Exact masked coefficients feed the published rank224/rank154 shared product and dot tensors. The triplet version saves64 static T per core round; all-column versions also remove the two head-mask/moment costs.

## Component evidence and continuing work

All component rows use the same132 fixed backwards-Euclid cases at entry865, cap890. Forward values are checked against an independent reference; return values, HMR phase, and clean scratch are checked separately. Component prices do not establish complete savings.

{chr(10).join(component)}

Current: {current}

Next: {next_action}

The frame8 forward/transpose extension passed but increased mean component cost405.83333333333 T versus the initial combination; it is excluded. Initial keyword and ledger-count failures, and all RAM admission stops, are preserved with their programs and configurations. No circuit is claimed for those stops.

## Memory and reproducibility

The original pipeline requested4.11 GiB plus3 GiB headroom and could not enter. A source-generated612,003,883-byte identity-circuit benchmark demonstrated exact binary roundtrip and native filename parsing at1.154606 GiB peak. The measured source-module residency plus50% margin justified an initial2.1 GiB build reservation. Trial002 then measured source1.260452 GiB and endpoint1.276428 GiB; matching builds reserve1.95 GiB after trial005 measured1.279972 GiB, rounded to1.30 GiB plus50%, with unchanged3 GiB headroom. This changes I/O only: self-generated compressed text is expanded to owned disk and parsed by filename, avoiding the full Python file-object buffer. Both fits and their seeds are unchanged.

See [reproduction instructions](REPRODUCE.md), input_manifest.json, decisions.md, and the evidence directory. Exact launch programs are retained by hash. Hash-verified expanded duplicates may be retired only while their compressed primary bytes remain; evidence/lossless_storage.jsonl records each such action. No host file is changed. No officials, packaging, submissions, workers or main writes were performed.

Updated {now}.

Credits: {credits}
'''
(HERE/'report.md').write_text(report)
iteration=dict(task='DQI',chat='D80',status='working',outcome='verified_improvement',
 scope='complete source plus both fits and own native diagnostic; no official claim',
 branch='d80-dqi-d79-continue-2026-11-20',owned_folder='gpt-answers/d80_dqi_d79_continue/',
 parent_commit='132dc214a422175df04ae001aa13379208e8990e',brief_commit='32dcc2a3af',
 comparator=best['comparator'],best_complete=best['trial'],current=current,next_action=next_action,
 result_path='gpt-answers/d80_dqi_d79_continue/report.md',reproduction_path='gpt-answers/d80_dqi_d79_continue/REPRODUCE.md',
 updated_utc=now,credits=credits)
(HERE/'iteration.json').write_text(json.dumps(iteration,indent=2)+'\n')
(HERE/'history_note.md').write_text(f'''# D80 owned history note

{state.splitlines()[0]}

Complete evidence: evidence/trials/{best['trial']}/summary.json. Raw{best['raw_sha256']}.
Both fits and4,096 native shots completed with no value/phase failures. Diagnostic only.

Current: {current}

Next: {next_action}

This note is inside the owned folder; no global task memory or selected release was changed.

Credits: {credits}
''')
print(json.dumps(dict(best=best['trial'],Q=q,mean_T=t,T_saved=saved,updated_utc=now)))
