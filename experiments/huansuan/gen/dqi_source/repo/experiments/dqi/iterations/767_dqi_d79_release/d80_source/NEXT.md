# Continue D80 from a complete checked gain

## Banked result and stop

Trial `d80_006_virtual_compact` is the best complete source build: Q890,
static T360,498, native mean T359,300.734, zero value and phase failures on
4,096 own diagnostic shots. Both inherited fits completed. It saves 512.734 T
against frozen D79 trial010 (T359,813.468), approximately +0.01386 total under
the brief's rough conversion. Raw SHA256:

`1abd01dedaeaad13194426261b221691268e7b88b53c5817eaf8e8d45c5e2912`

This chat continued beyond trial005's 374.215-T gain and stops at its practical
working-length boundary. No design family is closed. All D80 full builds and
native checks have finished or have recorded admission/build stops. Start with
`report.md`, `REPRODUCE.md`, `CONSTRUCTION.md`, `decisions.md` and the trial006
receipt. The 40 launch programs are frozen and hash-verified in
`evidence/programs/d80_006_virtual_compact/`.

## First bounded experiment: fit interaction of the simpler border

The all-column version without the compact six-coefficient tail already passes
the fixed 132-case forward/return panel at Q890 with no value, phase or scratch
failures. It costs 8 more static T before the complete fits than compact trial006.
Its simpler gate and measurement structure may expose different retention
opportunities; that is an untested hypothesis, not a predicted gain. The complete
price must recover those 8 T and lower the native mean. Do not alter fit seeds or
choose measurement draws.

On the existing prepared D80 workspace, use a new, unused trial path:

```bash
cd /workspace/q
PYTHONPATH=$PWD OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 .venv/bin/python -B gpt-answers/d80_dqi_d79_continue/build_lowmem_d80.py d80_007_virtual_all transpose11_scalar_leaf_loan_all
PYTHONPATH=$PWD OMP_NUM_THREADS=1 .venv/bin/python -B experiments/dqi/iterations/149_fast_build/fast.py check gpt-answers/d80_dqi_d79_continue/work/trials/d80_007_virtual_all/candidate.kmb --shots 4096 --cores 1
```

Preserve stdout/stderr and run the existing evidence-recording helpers as for
trial006. The successful trial006 budget remains sufficient for this closely
matched builder: 2 cores, 1.95 GiB plus the controller's unchanged 3 GiB headroom;
its measured maximum was 1.2828330993652344 GiB. Keep numerical threads at one.
Admission failure is a recorded stop, not permission to bypass the controller.
Inspect the 12-GiB owned-artifact cap before launching another complete build.
The closing manifest counts 9.715 GiB of logical owned work files, leaving
about 2.285 GiB. A new full build may exceed that headroom. Obtain the coordinator's
retention decision or work on the small interface/component probe first; do not
start a build whose working expansions would violate the recorded cap.
Do not delete trial artifacts; propose retention/release decisions to the
coordinator under RETENTION.md.

Promote only a complete Q<=890 result below T359,300.734 with no added native
failures, both fits and exact source/configuration hashes. Keep D79 as the frozen
campaign comparator and report the additional change versus trial006 separately.

## Next structural construction: paired n=8/7 payloads

Read the published `inputs/leader/gen/dqi/tools/dqi_zn_pdl2.py`,
`dqi_z2_pdr.py` and `dqi_int_pdrfix.py`, together with the current frame and
virtual-source interfaces. These are not drop-in replacements for the D79/D80
pipeline. The paired descent moves quotient corrections down to U-4, and the
return source warns about incomplete double-gap repairs.

The decisive first step is an explicit interface table at n=8/7: the physical
wires for each payload head, both quotient words, beta, source chart, gap flag,
gauge carrier and every outstanding classical phase debt. Include ordinary,
single-gap and double-gap states. Map each descent output to the required return
input before implementing the combined pair. Account for digit scales, source
normalization, zero predicates, both directions and restoration.

Use a new source hook and a new component name; never overwrite the best snapshot.
Retain the same fixed input/coin seeds and independent reference. Price a complete
forward/return pair at the current entry865/cap890 contract. A better component
only earns a complete build with both fits and the prescribed native check. The
fully charged monic-boundary probe remains another open construction if this ABI
does not pay; normalization and relay restoration cannot be omitted from its bill.

## What not to repeat without a changed construction

- The frame-8 forward/current-transpose extension passed the fixed panel but cost
  an extra 405.83333333333 mean component T relative to the frame-11/scalar pair.
- Keeping an extra parent flag through an arbitrary child needs a full helper
  ledger: 24 arithmetic helpers plus the child's own flag already use all 25.
  The scalar frame-2 loan is special and does not justify a generic flag loan.
- Trial001 and trial004 stopped at RAM admission. Trial003 stopped at an obsolete
  whole-pipeline debt-count assertion. The corrected ledger explicitly checks
  30 physical debts and two consumed quantum handoffs; it does not fake 32 debts.

## Handoff scope

The branch is `d80-dqi-d79-continue-2026-11-20`, rooted at D79 head
`132dc214a422175df04ae001aa13379208e8990e`. Write only in
`gpt-answers/d80_dqi_d79_continue/` unless a new task assigns another owner/path.
Read the current policy and coordinator record before resuming. Commit at most
10 minutes apart to allow transfer time within the required 15-minute cadence.

Trial006 is a proposed candidate; trials005 and002 are retained fallbacks. Large
payloads and fit state remain in the owned workspace, with hashes in the handoff
manifest; code and text are committed. No public compiled circuit is a build
input. A second fresh matching full build, independent source audit and official
confirmation are not claimed. Those integration steps belong to the coordinator.
No officials, packaging, submissions, workers or main writes were performed.

Credits: the lineage starting from Syed Asad Ali; Ertuğrul Özer; Areeb Ali;
Atakan Aldemir; Danish Ali / ThemBones / R81-DQI-FOLD.
