# Research log – checkpoint 04: chemistry loaders (2026-12-08)

Input: qc-main3.zip (adds handoff/chem/goodpjw_src = goodpjw2008 "Past the One-Norm Kink" notebook).

## 1. What the notebook contains
- It is a weight-refit notebook, not a loader generator (README is right).
- Embedded and extractable: maoxin123's loader 11 `f4c95d1e` (238 Toffolis/pass, same words) and goodpjw2008's
  v8 weights (XOR against Aaron Flouro's table `9868aa69`).
- Its own lever table: 1 Toffoli/loader pass = +0.00174 score; C 45->44 = +0.0707; lambda_eff -0.001 = +0.00024;
  invsqrt one qubit = +0.317.
- Public frontier = 33.6252. Every leading public notebook uses the same 15 loaders (Aaron Flouro's).

## 2. Verified gain (sandbox, official verifier, 8 shots/address)
public_r9 table + maoxin123 loader 11: PASS, T 12,872 -> 12,870, score 244,309,441 -> 244,271,481 (-0.016%).
Full version (Aaron's table + v8 weights) per the notebook: 244,258,684.73. Script: build_best_public_chem.py.

## 3. How the loaders are built (reverse-engineered + public descriptions)
| Family | Batches | Toffoli/pass | Structure measured here |
|---|---|---|---|
| "wired" | 2,3,4,6,8,9,10,12,13,14 | 199-205 | 82 ANDs into ancillas, ~118 products straight into word bits, 82 HMR + 1 CZ each |
| "unwired" | 0,1,5,7,11 | 238-245 | ~110 ANDs, 144 HMR, ~5,200 CZ phase fix-ups (measurement uncompute of richer functions) |
Public descriptions (maoxin123 3,375-T notebook; Areeb Ali): 11-bit address = bank + 4-bit offset; "searched 82-AND
high cache"; "131/126-AND middle block"; "5-AND tail closed over GF(2)"; "wired" batches read 5 predicates from the
incoming words; unwired batches use "an exact 96-product decomposition with a delayed low-AND schedule".
Data check: all 15 batches look statistically identical (1,219 distinct rows, ~50% ones), so the 40-T gap between
families is about wiring, not data.
Classical simulation of all 15 loaders over 1,219 addresses: exact, scratch clean; loaded words are a Givens gauge of
the npz words (match 97-100%, the verifier decodes the loaded ones).

## 4. Why loaders are the likely source of the leaders' gap (hypothesis, not proven)
Counting floor for one loader (products of linear forms over address + prev words + earlier products, 30 free output
bits x 1,219 rows): about 140-170 Toffolis vs 199-245 used. Loaders at ~150 each:
T_angles 6,450 -> ~4,500, T 12,872 -> ~10,900 (-15%) -> score x 1.056 -> 33.63 -> ~35.5, which is where the leaders are.
Also public: "dead words" (rows whose weights are zero do not affect any metric -> don't-cares) and "word descent".

## 5. Blocker
No loader generator in the repo. Known public sources:
- Kaggle notebook goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285 ("keeps the history of the loaders: dead
  words, word descent") - the -40544 slug is old; use `kaggle kernels list --user goodpjw2008` to get the live slug.
- maoxin123/qcc-33-135-3-375-toffoli-chemistry-loaders and maoxin123/qcc-33-625-3-224-ccx-chemistry-loader (recompiled all 15).
- GitHub Acceleratorer/quantum-circuit-compilation-clean, experiments/exp-074: a source port of goodpjw2008's loader compiler.
- Kaggle dataset syed3000/vqcc-own-circuit-portfolio (original chemistry loader compiler lineage).
