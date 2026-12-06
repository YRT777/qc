# D79 — leader/ours combination

**Result: a complete, reproducible source improvement; the leader target is missed.** Trial 010, `borders_v150_shear`, has **Q890, mean executed T359,813.468**, with **zero value and zero phase failures on 4,096 native host-law diagnostic shots**. Its common-R screen bill is **339,519,057,991**. It saves **1,148.830 T** against the byte-exact rebuilt v580 control and **476 T to screen precision** against v150's recorded fixed-bank mean.

The frozen leader's Q901/T343998.34 requires **T < 352554.21841982077 at Q890**. D79 is still **7,259.249580 T**, or **2.059044879% in equal-R bill**, above that threshold. The approximately 344k-T/Q≤890 goal is not met. No official result or promotion over the leader is claimed.

## Complete candidate and reproduction

- Raw SHA-256: `8e0bcf4622c2866b7046ffb5c0ae6a234eb0a8fc4ce2e5f3de8103e7ad681b4e`.
- Raw circuit: `work/trials/d79_010_borders_v150_shear/candidate.kmb`, 588,199,896 bytes.
- Existing compressed output: `work/trials/d79_010_borders_v150_shear/cache/final/dqi.kmb.xz`, 48,390,380 bytes; SHA-256 `09ac58740ff709049939b7cc780015d34896970d411477925ea285a414b84a27`.
- Generator: `build_d79.py <fresh_name> borders_v150_shear`, with the source hooks in this folder.
- Evidence: [native screen](evidence/trial010_native_4096.log), [complete summary](evidence/trials/d79_010_borders_v150_shear/summary.json), [resolved source configuration](evidence/trials/d79_010_borders_v150_shear/source_config.json), [input pins](input_manifest.json).
- Fresh-run instructions: [REPRODUCE.md](REPRODUCE.md). The 580 source tree's 544 archive members and leader archive's 275 members pass the retained integrity check. Only two byte-identical host-library copies were added to the private build tree.

Both retention fits ran. Initial static T was 361124; the first fit removed 113 T, and the endpoint fit made no change. Final static T is 361011. The source and endpoint used 286.30 and 159.95 seconds; total driver time was 453.59 seconds. Actual source/endpoint peak RAM was 2.71452332/2.73428345 GiB. The trial reserved 4.1 GiB plus the controller's separate 3 GiB headroom; future runs reserve 4.11 GiB from the updated observed peak plus 50%.

## Measurements and comparison basis

| Circuit | Q | Mean executed T | Value / phase failures | Basis |
|---|---:|---:|---:|---|
| supplied v143 | 890 | 361839.299 | 0 / 0 | same local 4,096-shot screen |
| byte-exact v580 control | 890 | 360962.298 | 0 / 0 | same local screen |
| D79 002, plain borders | 890 | 360794.298 | 0 / 0 | same local screen |
| v150, prior own best | 890 | 360289.467529 | not rerun here | coordinator's recorded fixed-bank mean |
| D79 007, wide tensors + four v150 sources | 890 | 359976.772 | 0 / 0 | same local screen |
| D79 008, plus source shear | 890 | 359880.772 | 0 / 0 | same local screen |
| **D79 010, original frame-8 route restored** | **890** | **359813.468** | **0 / 0** | **same local screen** |
| frozen leader file A | 901 | 343998.34 | not run here | coordinator's fixed four banks |

The four local input seeds are 149000–149003, supplied by the unchanged checker, with 1,024 shots per bank. Their byte hashes and coin initialization are in [native_bank_manifest.json](evidence/native_bank_manifest.json). They are own diagnostic draws, never official salts. The comparator is leader file A SHA prefix `2c043a9afc55a640`; the full compiled file is absent. Official bills quoted by the brief are external evidence and are not substituted for this equal-R comparison.

## What changed in the Python generator

The final source combines the leader's rank-154/rank-224 shared-product and dot tensors with our rebuilt 580/v150 lineage. Eight compatible plain Forney borders remove 168 T. The two complete outer product-row calls remove 154 T each, for another 308 T. These tensor substitutions use no extra qubits, measurements or resets. Their bilinear identities and in-place gate realization passed the donor's all-input symbolic checks.

Four frozen v150 mechanisms are added at their source interfaces: D74 alternate division returns, conditional flag retirement, sixteen aligned Karatsuba phase sites, and the full classical selector. Each original file is byte-pinned in `inputs/pinned_sources/` with its original repository path and commit in the manifest.

The eight D68b shear cells are rewritten in the Python emitter by the exact Boolean identity `f*x + y + f*y = y + f*(x+y)`. Temporary CNOTs expose and restore the shared source. The 16-case all-bit check passes; complete emission records four calls/eight cells and a 96-T reduction. D79 never edits a compiled gate list. The inherited retention fits remain part of the frozen build recipe.

An attempted extra frame-8 window was exact but more costly than the existing route after tensor substitution. Trial 010 removes only that added route. Relative to 008, source emission saves 71 static T but the first fit retains four fewer T savings; the complete native improvement is **67.304 T**. This is why the retained result is priced after both fits rather than by adding isolated kernel estimates.

The D74 addition legitimately increases cubic20 calls from 42 to 50. We use the pre-existing exact-50 580b checker, retain all other phase/lifecycle assertions, separately count eight D74 additions, and require `calls == deferred == repaid == 50`. No dirty-scratch check is suppressed and no counter is falsified.

## Stronger component checks and rejected ports

The fixed gap panel constructs coprime polynomials backwards through Euclid. It has 33 selected degree patterns, four realizations each, seed 2026112079, and measurement seed 2026112080. At the actual **865-wire entry and Q890 cap**, both the unmodified core and the wide-plus-shear source pass independent Bezout forward values and return value/phase/scratch checks on all 132 cases. [Inputs](evidence/gap_core_inputs.json) and [results](evidence/gap_core_result.json) are retained. This is a selected structural panel, not an exhaustive DQI proof.

A separate attempt reconstructed an unfused converter from the released Atakan source and added the leader's paired descent/return. At a matched 853-wire component entry it passes 64 fixed diagnostic inputs but costs Q899/T104448.25 round trip, versus our core's Q878/T104372.125. It is not integrated. The implicit-monic variant passes at entry 841/Q899/T103954.21875, but has a different input contract. Normalization and the complete surrounding state were not paid in that probe.

An early width interpretation was corrected: the 853-wire fixture omits 12 wires of complete outer context. The real entry is 865. Its component Q878 corresponds to complete Q890; the monic result is not a drop-in width saving.

## Preserved failures and input gaps

| Attempt | Observed outcome |
|---|---|
| 000 / 003 / 009 | RAM admission stop before circuit emission |
| 004 | complete emission, then D79 assertion found only one patched outer call; real return uses the separate seam |
| 005 | installation rejected the D66f seam closure wrapper |
| 006 | complete emission, then inherited 42-call accounting assertion rejected the genuine 50 calls; initial-only native result is labelled separately |
| first monic probe | missing `root_pre_partial` binding before emission |
| second monic probe | execution environment lost, no result observed |
| third monic probe | unchanged fixed-seed retry completed and passed |

The closure fix patches the underlying generator and rebinds its exact captured function while preserving D66f's mask merge and assertions. Every failed source version and log is retained. Compressed primary circuits remain intact; only earlier exact expanded duplicates were retired after raw/compressed hash equality, as recorded in `evidence/lossless_storage.jsonl`.

The leader archive explicitly omits `kv_unfused5`, its `kv_unfused4_z2` base and `zptrace/z9C_oracle.json`. D79 did not invent those inputs or claim an unchanged leader rebuild. The public Atakan reconstruction is labelled as a different base. No ongoing 759/760 worker results were inspected.

## Stop and handoff

This chat stops at its practical length/context limit **after the active construction, fits and native check completed**. It is an unsuccessful ending against the leader objective, with a reproducible complete improvement over our prior line. No D79 build is left running. [STATE.md](STATE.md) gives the exact continuation and [NEXT.md](NEXT.md) specifies a different next construction: port one paired payload block into our existing frame ABI at n=8/7, preserving and charging every flag, scale and phase seam before attempting further frames.

All writes and commits remain in the owned branch/folder. There were no official runs, packaging, submissions, salt searches, reroll labels or worker launches. Host files are unchanged.

Credits: **the lineage starting from Syed Asad Ali**, **Ertuğrul Özer**, **Areeb Ali**, Atakan Aldemir, and Danish Ali / ThemBones / R81-DQI-FOLD. Original Apache-2.0 notices and source provenance are preserved.
