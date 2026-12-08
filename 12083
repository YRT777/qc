# Research log – checkpoint 05: why 5 chem loaders cost 40 Toffolis more (2026-12-08)

Input: qc-main4.zip (adds handoff/chem/loader_sources: maoxin123 notebooks 224 and 4022).

## 0. Sources
- Both maoxin123 notebooks only re-package the bundle loaders and weights. Neither one contains a loader generator. Confirmed.
- Repo name in loader_sources/README is misspelled: the GitHub account is `Acceleratorer`, not `Accelerator`.
  The dataset is `syed3000/vqcc-own-circuit-portfolio`, not `vqcc-quantum-circuit-portfolio`. Both are worth retrying once.
- Our own repo already has a loader compiler: experiments/chem_refit/toolkit/compiler/rank_parity.py
  (bilinear "rank" lookup: 7 high + 4 low address bits, products = sum ceil(rank/2) per output).

## 1. Deletion scan of all 15 public loaders (psim.py + scan_del.py)
Exact classical + phase simulator over all 1,219 addresses, 3 measurement seeds.
For every CCX, 3 edits were tried: delete the CCX alone; delete it plus its CZ fix-up; delete it plus its HMR and all fix-ups.
Result: **0 removable Toffolis in all 15 loaders (3,225 CCX)**. The loaders have no slack at the gate level.

## 2. The cheap/expensive split comes from the TABLE, not the circuits (rankmodel.py, pred_scan.py)
Cost model: products = sum over 30 output bits of ceil(r/2). Here r is the GF(2) rank of the 77x16 (high x low address)
truth matrix of the batch delta (b_k XOR b_(k-1)), taken modulo high-only and low-only parts.
Calibration: k3 -> 200 (rank_parity 199-205), k1 -> 240 (rank_parity 240).
| Batches | Model | Rank of delta bit 0 in each word |
|---|---|---|
| 2,3,4,6,8,9,10,12,13,14 | 200 | **0** for all 5 words (bit 0 = A(high) XOR B(low): "coded") |
| 0,1,5,7,11 | 240 | 15 (full) |
- **5 words x 8 products = 40 = the measured gap (199-205 vs 238-245).**
- In 10 of 15 batches, the table is a "coded-word table": the lowest bit of every word equals the same bit of the
  previous batch's word, XOR a high-only function, XOR a low-only function. Those output bits cost 0 Toffolis.
- Reading 1 predicate bit from the incoming words ("wiring") lowers the model cost in **no** batch.

## 3. Can the 5 expensive batches be coded too? (code_probe.py)
- Flips needed: about 480 per column, which is 40% of rows; 2,392 for batch 1 alone and 11,976 for all five batches.
- Batch 1 test: force the flips (one-step best direction), then refit the weights.
  e2: 0.0200 -> **0.425 after the flips -> 0.209 after 80 iterations of weight refit** (limit 0.020).
- So coding another batch on this table is **impossible**. It would need a new table fitted with the coding
  constraint from the start (word-level fit). This is most likely what the leaders' "new word tables" are.

## 4. What one more coded batch is worth
-40 Toffolis per pass = -80 T = -0.62% chem cost = about +0.07 score per batch. All four codable batches (1,5,7,11) = about +0.28.
Batch 0 is (b0 XOR 0), so bit 0 of the words themselves would have to be separable: same method, same cost.

## 5. Status
- Loaders: closed at the gate level. The only lever is the table (a new coded fit). That is a big word-level project:
  quantised Givens angles + parity constraints + weights, with e2 / e1 / E_gap held at their limits.
  We have the parts: an exact e2 model, Givens gradients, an exact single-move scorer and the official verifier.
- Best verified chem file so far: public_r9 + maoxin123 loader 11 = 244,271,481 (ckpt 04).

## Files
psim.py (phase-exact loader simulator), scan_del.py (deletion scan), rankmodel.py (cost model),
pred_scan.py (+ pred_scan.json), code_probe.py (coding feasibility), core.py (e2 model + Givens gradient).
