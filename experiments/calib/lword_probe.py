"""对 late_lword_probe 的 29 个 wire，逐个试「用其他 wire 的二次组合精确重构」。"""
import os, sys, json, itertools, time
os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
from pathlib import Path
QC = Path('/Users/yurentao/Documents/分析/kaggle/QC')
BASE = QC/'data/raw/public_parts/nov10c/sources/invsqrt_20p032_verified_source/invsqrt_20.032119x_verified/source/baseline'
sys.path[:0] = [str(BASE/'radical_phase'), str(BASE/'radical_linear'),
                str(BASE/'qubit'), str(BASE/'round5_arithmetic')]
import address_quadratic as A
MASK = (1 << 256) - 1

def parity(names, values, constant):
    out = 0
    for q in names:
        out ^= constant if q == -1 else values[q]
    return out

def relation_value(rel, values, mask):
    out = 0
    for left, right in rel['products']:
        out ^= parity(left, values, mask) & parity(right, values, mask)
    return out ^ parity(rel['linear'], values, mask)

def exact_quadratic(tables, target, goal, omitted=()):
    variables = []
    base = {}
    A.add(base, MASK, 1 << 127)
    for q, value in sorted(tables.items()):
        if q in set(omitted) | {target}:
            continue
        residual, _ = A.add(base, value, 1 << len(variables))
        if residual:
            variables.append(q)
    n = len(variables)
    pairs = list(itertools.combinations(range(n), 2))
    quadratic = {}
    for k, (i, j) in enumerate(pairs):
        residual, _ = A.reduce(base, tables[variables[i]] & tables[variables[j]])
        A.add(quadratic, residual, 1 << k)
    residual, _ = A.reduce(base, goal)
    residual, pm = A.reduce(quadratic, residual)
    if residual:
        return None
    products, _ = A.factor(pm, pairs, n)
    names = lambda bits: [q for i, q in enumerate(variables) if bits >> i & 1]
    encoded = [[names(l), names(r)] for l, r in products]
    remaining = goal
    for l, r in encoded:
        remaining ^= parity(l, tables, MASK) & parity(r, tables, MASK)
    residual, linear = A.reduce(base, remaining)
    if residual:
        return None
    res = dict(target=target, products=encoded,
               linear=([-1] if linear >> 127 & 1 else []) + names(linear),
               toffolis=len(encoded), n_vars=len(variables))
    if relation_value(res, tables, MASK) != goal:
        return None
    return res

d = json.load(open(BASE/'round5_arithmetic/late_lword_probe.json', encoding='utf-8'))
for ck in d['checkpoints']:
    if ck['checkpoint'] != 11917:
        continue
    tables = {int(k): int(v, 16) for k, v in ck['tables'].items()}
    print(f"checkpoint 11917: {len(tables)} 个 wire", flush=True)
    ok = []
    t0 = time.time()
    for tgt in sorted(tables):
        r = exact_quadratic(tables, tgt, tables[tgt])
        if r:
            ok.append(r)
            print(f"  q{tgt:<4} ✅ T={r['toffolis']:>3}  products={len(r['products'])}  linear={len(r['linear'])}  变量={r['n_vars']}", flush=True)
    print(f"\n耗时 {time.time()-t0:.1f}s，可重构 {len(ok)}/{len(tables)}", flush=True)
    print(f"⇒ 若全部省略，重构总 T = {sum(x['toffolis'] for x in ok)}", flush=True)
    (QC/'experiments/calib/lword_hits.json').write_text(json.dumps(ok, indent=1))
    print('已存 experiments/calib/lword_hits.json')
