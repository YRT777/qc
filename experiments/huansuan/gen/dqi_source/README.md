# Quantum 2026 v156: dqi generator source (private)

Rebuilds the v156 dqi member(s) from this archive alone: candidate `dqi/767_dqi_d79_release/release_d80`.
Run `python -B build.py OUTDIR`; every file in `SHA256SUMS` must match. Needs Python 3.13 and numpy.

## Lineage, original builder first

1. Syed Asad Ali, VQCC Own-Circuit Portfolio v12 DQI builder (Apache-2.0)
2. Areeb Ali, public notebook version 8 (retained products)
3. Ertuğrul Özer, extractor cutoff
4. Atakan Aldemir and co-credited authors, qcc-c44-five-helper-release-sources (Apache-2.0)
5. Team ThemBones (Danish Ali), published DQI generator modules (Apache-2.0)
6. Quantum 2026 DQI generator line (later stages)

## Contents

- `repo/experiments/dqi/iterations/767_dqi_d79_release/package_d80/`: the coordinator's handoff package (q2026-handoff-v1); its `RECIPE.json` lists every build file and repository input with its SHA-256, from a traced build.
- `repo/...`: every repository file the traced build read (same paths as in the repository).
- `build.py` + `BUILD.json`: the generic entry point; `MANIFEST.json`: every archived file and where it came from.

## Files that are not ours

`repo/host_provided/` holds competition files, used under the competition terms. Public inputs keep their own licence files (listed in the lineage above).
