# Reproduce D79's complete generator trials

This is a source experiment on branch `d79-dqi-leader-combine-2026-11-20`, based on `c1a219dd3339540a043832dd4a82e75e29d5d837`. All D79 writes belong under `gpt-answers/d79_dqi_leader_combine/`. The instructions below reproduce diagnostic circuits; they do not run officials, select salts, package a submission or launch workers.

## Inputs and environment

Use the owner's `dqi_kit_v2.tar.gz` and `dqi_v143.kmb.gz`. Perform the authorized initial setup in `/workspace/q`: unpack the kit, expand v143, and create `.venv` with Python 3.13, `numpy==2.3.5`, `scipy==1.16.3`. The observed Python was 3.13.5. The v143 raw SHA-256 must be `35dda44ffb6f5c43b79c15556a41b042d172659e350f9f68c0d63384dee176e4`.

Place this branch's owned folder at `/workspace/q/gpt-answers/d79_dqi_leader_combine`. Fetch these inputs through the GitHub connector from `dziyanavalenta/quantum_2026`, saving them under the owned folder:

| Branch | Repository file | Local file |
|---|---|---|
| `gpt-inputs-dqi-2026-11-17` | `gpt-inputs/dqi_best_580/builder580.zip` | `inputs/builder580.zip` |
| `gpt-inputs-dqi-2026-11-20` | `gpt-inputs/leader_dqi_gen_2026-11-20.zip` | `inputs/leader_dqi_gen_2026-11-20.zip` |

`input_manifest.json` pins the archive sizes and SHA-256 hashes. The four small v150 source files under `inputs/pinned_sources/` are committed on this branch despite the general input ignore rule; their original source paths and hashes are in the manifest. The full 580 archive is necessary because a plain source checkout omits build-time geometry and component receipts. D79 does not regenerate or substitute those supplied numerical inputs.

From `/workspace/q`:

```bash
.venv/bin/python -B gpt-answers/d79_dqi_leader_combine/prepare_inputs_d79.py
```

This extracts the two byte-pinned archives under the owned directory and copies the unchanged host `kickmix.so` into two private build-tree locations. It never changes a host file. It refuses an existing file that differs from the archive. `--verify-only` checks an existing setup without writing. All 544 files in the current private 580 source tree are identical to the archive; its only additions are those two unchanged library copies. The host library SHA-256 is `c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e`.

## Complete builds

Run one complete build at a time with a fresh trial name. The driver uses the supplied shared resource controller, two cores, one numerical-library thread, and a 120-second admission timeout. The narrow modes reserve 3.05 GiB. Trials 006–009 reserved 4.4 GiB for the v150 composition; after both completed modes measured below 2.733 GiB, trial 010 used 4.1 GiB. Its actual endpoint peak was 2.73428345 GiB, so subsequent runs reserve **4.11 GiB** (round peak to 2.735, multiply by 1.5, round upward). The controller additionally requires 3 GiB of RAM headroom. Do not bypass it. Keep the experiment within the recorded 12 GiB new-artifact budget.

```bash
PYTHONPATH=$PWD OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  .venv/bin/python -B gpt-answers/d79_dqi_leader_combine/build_d79.py \
  replay_control_001 control580

PYTHONPATH=$PWD OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  .venv/bin/python -B gpt-answers/d79_dqi_leader_combine/build_d79.py \
  replay_parts_001 wide_v150_parts

PYTHONPATH=$PWD OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  .venv/bin/python -B gpt-answers/d79_dqi_leader_combine/build_d79.py \
  replay_shear_001 wide_v150_shear

PYTHONPATH=$PWD OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  .venv/bin/python -B gpt-answers/d79_dqi_leader_combine/build_d79.py \
  replay_borders_001 borders_v150_shear
```

The outputs are `work/trials/<name>/candidate.kmb`, `receipt.json`, both resolved configurations, both build logs, and `cache/{backbone,final}/` with both compressed circuits and fit evidence. The first fit uses the inherited seed **20261112**. The endpoint fit reruns even when it makes no changes. The driver hashes the expanded raw payloads. No compiled gate list is edited by D79. The existing retention fits remain part of the frozen generator recipe.

`source_child_d79.py` installs the reviewed 648 tracking stand-in and redirects the build's private scratch path into the owned trial directory. Its control mode changes no scientific generator behavior. The control must reproduce raw SHA `b8214c287fa4bc616413159ac1c7ed6fa4f2337d8e405e5aa90ecc864b1dec80`; the driver asserts that equality. Trial 007 (`wide_v150_parts`) produced raw SHA `7742b1551a2301172f3ff5999ddd759f4831e341e92b522dd4a417d9895c8567`. Later trial identities and all actual native results are in `report.md` and `evidence/`.

The final D79 construction is **`borders_v150_shear`**. Trial 010 produced raw SHA **`8e0bcf4622c2866b7046ffb5c0ae6a234eb0a8fc4ce2e5f3de8103e7ad681b4e`**, Q890, mean T359813.468, zero value/phase failures on 4,096 shots. Its initial circuit had static T361124; the first fit removed 113 T and the endpoint fit removed zero. The current resource-estimate correction changes admission metadata only; the observed trial's original driver is retained as `evidence/source_versions/build_trial010_4_1.py`.

`wide_v150_parts` applies plain shared-product tensors, the two outer product rows, the frame-8 forward route, D74 alternate divisions, conditional flag retirement, sixteen Karatsuba phase sites and the full selector. The 50-call cubic checker is the existing 580b checker; eight extra D74 calls are separately counted. `wide_v150_shear` additionally replaces the eight D68b shear cells in the Python emitter by their exact Boolean identity. It adds no qubits, measurements or resets. `borders_v150_shear` retains all of these exact changes except the added frame-8 route: the original route at n=8 is cheaper once the plain borders use the new tensors.

## Native diagnostic screen

Use the owner's command exactly from `/workspace/q`, with the chosen fresh raw output:

```bash
PYTHONPATH=$PWD OMP_NUM_THREADS=1 .venv/bin/python -B \
  experiments/dqi/iterations/149_fast_build/fast.py check \
  gpt-answers/d79_dqi_leader_combine/work/trials/replay_shear_001/candidate.kmb \
  --shots 4096 --cores 1
```

This generates its own deterministic host-law inputs and measurement coins. These are not official salts. Check Q, mean executed T, value failures and phase failures; compare failure counts against the supplied v143 control. The complete checks here reported zero value and phase failures. A passing screen does not prove an official result or justify an unrecorded selection by draw.

The four native banks have input seeds **149000, 149001, 149002, 149003**, 1,024 shots each. `evidence/native_bank_manifest.json` pins their bytes and records the checker coin initialization. Those seeds are supplied by `gen_shots.py`, not searched by D79.

## Additional evidence and failures

`check_tensors_d79.py` independently invokes the donor's all-input bilinear and symbolic gate checks. `check_gap_core_d79.py` builds 132 coprime polynomial inputs backwards through Euclid: no gaps, every isolated omission, separated pairs, and two separated triples. It uses fixed seed **2026112079** and measurement seed **2026112080**, an independent Bezout matrix solve, and the real 865-wire entry with a Q890 ceiling. It checks values in the forward direction and values, phase and every scratch bit on return. `evidence/gap_core_inputs.json` stores every input and label.

The gap runner calls the diagnostic harness before full emission. It uses the 580 inputs and does not need the Atakan archive. The separate leader-core probes do need that public source: its archive and nested-source hashes are in `input_manifest.json`; extract the downloaded ZIP into `inputs/atakan_release/`, then decompress its `release_source.xz` (a ZIP stream) into `inputs/atakan_base/`. No Atakan file is needed by the complete 580-based build itself. To rerun diagnostic components in a fresh copy, keep their fixed output JSON paths empty; preserve prior evidence instead of overwriting it.

```bash
PYTHONPATH=$PWD OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  .venv/bin/python -B gpt-answers/d79_dqi_leader_combine/run_component_ours_d79.py \
  gap_replay_001 component_gaps
```

Trials 000/003 stopped at RAM admission. Trial 004 missed the real return-seam alias; trial 005 rejected its D66f closure wrapper. Trial 006 emitted a circuit but failed the inherited 42-call counter after D74 legitimately added eight calls; its initial native screen is separately labelled and is not a fitted candidate. Source versions, logs and configurations are retained. The monic-root component's first attempt lacked a binding, the second was interrupted by environment loss, and the unchanged fixed-seed retry completed. Do not report interrupted or failed attempts as passes.

## Scope of the leader reconstruction

Trial 009 also timed out at RAM admission before source emission. Trial 010 retries that same construction using the subsequently measured full-mode RAM estimate; no gate or headroom check is bypassed.

The published leader archive omits `kv_unfused5`, its `kv_unfused4_z2` source tree, and `zptrace/z9C_oracle.json`. Its file A is also absent. D79 uses the released exact tensors and separately probes an explicitly labelled reconstruction of the public Atakan core. It does not claim to rebuild leader file A or treat that different core as the unpublished leader's exact implementation.

Credits: **the lineage starting from Syed Asad Ali**, **Ertuğrul Özer**, **Areeb Ali**, Atakan Aldemir, and Danish Ali / ThemBones / R81-DQI-FOLD. Preserve the input archives' Apache-2.0 notices, licences and upstream credits.
