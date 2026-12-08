# Research log – checkpoint 03: chemistry on the public R9 file (2026-12-08)

Input: qc-main2.zip, handoff/chem/public_r9 (goodpjw2008, R9 B127 C45 brot7, 15 circuits).
Environment: sandbox, Python 3.12, kickmix 1.0.0 from PyPI, official dfthcsos verifier from handoff.

## 1. Baseline reproduced
Official verify (4 shots/address, 58 s): PASS, score 244,309,440.86, lambda_eff 46.86398, T 12,872, Q 405.
| Part | Toffoli | Share |
|---|---|---|
| ANGLE loaders (15 circuits x 2 passes) | 6,450 | 50% |
| inner state prep | 4,137 | 32% |
| Givens rotations | 1,950 | 15% |
| outer state prep | 335 | 3% |
Q = persistent 118 (outer 40 + inner 43 + angle words 35) + temporary max(287 inner, 82 loader) = 405.
Metrics: error_1 0.0199999999600, error_2 0.0199999999611, E_gap 3.914898000017 (floor 3.914898), Lambda 282.454.

## 2. Loader circuits (per pass)
| circuits | CCX each | HMR each |
|---|---|---|
| 2,3,4,6,8,9,10,12,13,14 (10 circuits) | 199-205 | 82 |
| 0,1,5,7,11 (5 circuits) | 239-245 | 144-147 |
Total 3,225 CCX per pass = verifier's 3,225. Gates: unconditional CCX on linear forms of address bits and
word bits (word bits = previous batch, allowed by the host's reachable-state rule), CX fan-out, HMR+CZ uncompute.
=> If the 5 expensive circuits used the ~200 construction: about -200 per pass = -400 T = -3.1% score.

## 3. Word-level refit headroom (fit side)
| Test | Result |
|---|---|
| Local packed error_2 | 0.019999999961070 (verifier 0.019999999961071) |
| Exact single-word move scorer (moves.py, Gram identity) | matches brute force to 1e-15; full sweep 164 s on 1 CPU |
| Full sweep of all +-1 moves on 1,143 two-body rows | 1,118 rows have an improving move, but best-per-row sum = -4.0e-6 in e2^2 -> e2 0.02000 -> 0.01990 (0.1 mHa) |
| w-only refit, contraction kept exactly | e2 0.020000 -> 0.019941 (0.06 mHa), Lambda_h2 268.50 -> 269.23 |
| Min Lambda_h2 at e2 cap 20 vs 21 mHa (words + contraction fixed) | 268.4986 vs 268.4993: extra e2 budget buys ~nothing |
Conclusion: the public fit is tight. Word-level slack is worth ~0.1-0.3 mHa per sweep, and slack alone does not
lower Lambda; it could only pay for one C column (C 45->44, -80 T, -0.6%). LOW VALUE: parked.

## 4. Where the leaders' gap can be
Leaders are ~16% better in the product of the three ratios; invsqrt is tied (60,146).
Loaders are 50% of chem T. Rough counting bound for one loader (11 address bits, 35 output bits, 1,219 rows):
~130-150 AND gates vs 199-245 used. This is a heuristic floor, not a construction, but it is the largest pocket.

## 5. Next step (needs input)
The generator of the public loaders is NOT in the repo. Get it:
  kaggle kernels pull goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-40544 -p <dir>
(the .ipynb source, not the output). With it: (a) find why 5 circuits need ~240 CCX, (b) try edge reordering
(commuting Givens edges permute word columns losslessly) and gauge choices so every batch uses the ~200 form,
(c) verify each new family with the official verifier on the laptop.

## Files
- core.py: exact packed error_2 / Lambda_h2, Givens decode (matches verifier bit-for-bit)
- moves.py: exact delta(e2^2) for every single angle-word move, batched per row
