# D80 exact source constructions

This note explains the generator changes. Complete prices and acceptance are in
`report.md` and the per-trial receipts; component prices are not substituted for
whole-circuit results. The frozen comparator is D79 trial010 at Q890 and native
mean T359,813.468.

## Existing frame 11: current transpose and shear

The inherited source already uses a forward window at frame 11. D80 dispatches
the current D68b five-mode transpose there too, retaining modes 000, 100, 010,
001 and 101 and D79's exact shear. The original window sets, source predicates,
quotient handoffs and phase checks remain. The new complete construction has six
physical shear calls, checked explicitly, instead of D79's four. It does not
install the historical 636/574 transpose implementation that had added failures.

The fixed component round saves 170 static T. A frame-8 extension was separately
measured and increased component mean T by 405.83333333333 relative to the
frame-11/scalar combination, so it is excluded.

## Scalar leaf: keep the pivot unnormalized

Write the original pivot as a, beta as b, the gap predicate as h=[a=0], and the
two payload heads as (u,t). The exact ordinary map is

    (u,t) -> (u/(a*b), t).

On the gap branch the exact map is

    (u,t) -> (t/b, (u/b+c*t)/p).

D80 conditionally divides u by b before the local map and applies the common
division by b afterwards. Reversing the same operations implements return.
The two-head conditional scale costs 120 T instead of the removed 168 T in each
direction, giving 96 static T per component round. Both beta contexts, the
local quotient repayment and the original flag-phase repayment are retained.

The frame-2 parent's predicate zero(B[-1]) is exactly the scalar child's
predicate zero(A[-1]) on the same unchanged word. Retaining that one quantum
flag across the child uses 24 arithmetic helpers plus one flag, fitting the same
25-wire allowance. It removes four 11-T flag queries across the round: 44 T.

The accounting is explicit: each direction has 15 physical measured local
debts with their exact labels and one consumed quantum handoff. The whole
pipeline checks 30 physical debts and the two handoffs [(False,2),(True,2)].
The inherited 32-debt count is not satisfied by inventing measured debts. The
entry-point replacement first reconstructs the inherited patched function and
requires its bytecode, constants and names to match before changing only these
accounting assertions. Trial003's obsolete-count failure is retained.

## Virtual borders: reclaim the reciprocal's helpers

The direct virtual frames at lengths 8, 7, 6 and 5 contain two kinds of complete
operation. Source arithmetic changes A and restores B. Border arithmetic changes
RHS and restores B. These complete operations commute. D80 moves each initial
border after source-forward and each final border before source-reverse. The
beta reciprocal is then absent during the border, exposing 24 helper wires
without another inversion, another debt or a larger Q.

At evaluation point p the effective coefficient is

    C_eff[p] = (1 + g*(p+1))*C[p],

where g is the gap flag and addition is in the binary field. Point 1 requires no
mask. Holding masks for points 0 and 2 takes 24 AND T and 24 helpers. The
published shared product/dot rank-224 tensor costs 28 T less than the separate
products, giving a net 4 T per border. The first complete border variant uses
this triple only: 16 borders give 64 static T.

The all-column variant also masks the remaining coefficient pairs or singleton.
This removes the original two head-mask/moment costs. Product tensors implement
the lower border; dot tensors implement the upper border in its dual evaluation
basis. Coefficients are restored before their retained masks are retired. Every
mask, tensor and transient operation is included in the cost ledger.

## Compact tail: a transient mask at nonzero point 3

For six coefficients, the remaining points 3,4,5 can share a second rank-224
tensor. Three simultaneously held 12-bit masks would exceed the helper budget.
Instead, for nonzero p first perform

    m = g*C_old;
    C_new = C_old + (p+1)*m.

The identity

    m = g*p^-1*C_new

holds for both g=0 and g=1. Apply the Clifford constant transform p^-1 to
C_new, retire m using the exact AND payer, and restore the constant transform.
This leaves C_new live and frees its 12 helpers. Points 4 and 5 then use the
24 available helpers; the shared tensor follows. After their masks are retired,
the inverse controlled constant restores point 3.

The transient pair costs 24 T, the two held masks cost 24 T, and the rank-224
tensor costs 224 T: 272 T versus the former pair-plus-singleton's 274 T. Four
such borders save another 8 static T. The scalar payer and restoration identities
were exhaustively checked for p=3 and p^-1, both g values and all 4,096 field
elements: 16,384 cases. Quantum phase and clean-scratch behavior are separately
checked by the fixed component panel.

| Coefficient count | Borders per complete core round | Compact saving per border |
| --- | ---: | ---: |
| 4 | 4 | 16 T |
| 5 | 4 | 18 T |
| 6 | 4 | 8 T |
| 7 | 4 | 8 T |

The compact borders therefore save 200 static T per core round. Combined with
the frame-11 change, scalar leaf and flag handoff, the component static saving
is 170+96+44+200=510 T. Retention fits can change the whole-circuit saving, and
executed mean T also depends on measurements; only the complete native receipt
determines promotion.

For complete trial006, initial static T is 360,614. The first unchanged fit
removes 116 T and the second removes none, giving final static T360,498. Against
D79's final static T361,011 this is a 513-T reduction. The prescribed native
screen reports mean T359,300.734, a 512.734-T reduction, with Q890 and zero
value/phase failures on 4,096 shots.

## Scope and remaining work

All component comparisons use the same 132 backwards-Euclid fixtures (input
seed 2026112079, coin seed 2026112080), an independent forward-value reference,
and separate return-value, HMR-phase and clean-scratch checks. Complete builds
recompute both inherited fits at seed 20261112 and use the prescribed 4,096-shot
native check with its own seeds 149000 through 149003. These are diagnostic
checks, not official runs or a proof of official failure equivalence.

The public paired-payload descent/return is a different ABI: it moves quotient
corrections down to U-4, and the return source warns about incomplete double-gap
repairs. A later port must resolve that contract before using it. The monic
boundary option likewise needs a complete charge for normalization, both scales
and relay restoration. Neither is included in a D80 result.

Credits: the lineage starting from Syed Asad Ali; Ertuğrul Özer; Areeb Ali;
Atakan Aldemir; Danish Ali / ThemBones / R81-DQI-FOLD.
