"""对 v22 的某个 checkpoint，逐个 wire 试「能否用其他 wire 的二次组合精确重构」。
用 mrmeows 的 exact_quadratic（GF(2) 消元，非搜索）。
"""
import os, sys, importlib.util, time
os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
import numpy as np
from pathlib import Path

QC = Path('/Users/yurentao/Documents/分析/kaggle/QC')
BASE = QC/'data/raw/public_parts/nov10c/sources/invsqrt_20p032_verified_source/invsqrt_20.032119x_verified/source/baseline'
sys.path[:0] = [str(BASE/'radical_phase'), str(BASE/'radical_linear'),
                str(BASE/'qubit'), str(BASE/'round5_arithmetic')]
sys.path.insert(0, str(QC/'data/raw/verifiers/invsqrt'))
import kickmix as km
import verify_submission_invsqrt as IV

spec_ = importlib.util.spec_from_file_location('L6', BASE/'round5_phase/l6_exact.py')

# 不 exec l6（它会读不存在的文件），只抽出 exact_quadratic 依赖 A / parity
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

def exact_quadratic(tables, target, goal, omitted):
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
    import itertools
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
    encoded = [[names(left), names(right)] for left, right in products]
    remaining = goal
    for left, right in encoded:
        remaining ^= parity(left, tables, MASK) & parity(right, tables, MASK)
    residual, linear = A.reduce(base, remaining)
    if residual:
        return None
    res = dict(target=target, products=encoded,
               linear=([-1] if linear >> 127 & 1 else []) + names(linear),
               toffolis=len(encoded), variables=len(variables),
               affine_dimension=len(base), quadratic_dimension=len(quadratic))
    if relation_value(res, tables, MASK) != goal:
        return None
    return res


def main():
    kmb = QC/'submissions/v22/invsqrt.kmb'
    c = km.Circuit.from_file(str(kmb))
    lines = c.to_kmx().splitlines() if hasattr(c, 'to_kmx') else None
    if lines is None:
        tmp = QC/'experiments/calib/v22.kmx'
        c.to_file(str(tmp), format='kmx')
        lines = tmp.read_text().splitlines()

    CPS = [int(x) for x in os.environ.get('CPS','20000').split(',')]
    for AT in CPS:
        N = 3133452
        xs = np.arange(1, N + 1, dtype=np.uint64)
        mask = (1 << N) - 1
        # 符号执行到 AT
        Q = c.num_qubits
        st = [int.from_bytes(np.packbits(((xs >> j) & 1).astype(np.uint8), bitorder='little').tobytes(), 'little')
              for j in range(22)] + [0] * (Q - 22)
        import re
        QRE = re.compile(r'\bq(\d+)\b')
        for i, l in enumerate(lines):
            if i >= AT: break
            tok = l.split()
            if not tok: continue
            op = tok[0]
            q = list(map(int, QRE.findall(l)))
            if op == 'X': st[q[0]] ^= mask
            elif op == 'CX': st[q[1]] ^= st[q[0]]
            elif op == 'CCX': st[q[2]] ^= st[q[0]] & st[q[1]]
            elif op == 'CSWAP':
                v = st[q[0]] & (st[q[1]] ^ st[q[2]]); st[q[1]] ^= v; st[q[2]] ^= v
            elif op == 'SWAP': st[q[0]], st[q[1]] = st[q[1]], st[q[0]]
            elif op in ('HMR', 'R'): st[q[0]] = 0
            elif op.startswith(('Z_POW', 'Z', 'CZ', 'CCZ', 'S', 'T', 'NEG', 'BIT_', 'REGISTER', 'APPEND', 'INFO', 'PUSH', 'POP')):
                pass
            else:
                pass
        tables = {j: v for j, v in enumerate(st)}
        print(f"checkpoint op={AT}: {sum(1 for v in st if v)} 个非零 wire / {Q}", flush=True)
        print(f"{'wire':>5} {'可重构':>6} {'T':>4} {'products':>9} {'linear':>7}", flush=True)
        hits = []
        t0 = time.time()
        for tgt in range(Q):
            if not st[tgt]: continue
            r = exact_quadratic(tables, tgt, st[tgt], omitted=[])
            if r:
                hits.append(dict(r, at=AT))
        # 只打印汇总
        from collections import Counter
        ct = Counter(h['toffolis'] for h in hits if h['at'] == AT)
        print(f"  ⇒ op={AT}: 可重构 {sum(1 for h in hits if h['at']==AT)}/{Q}  T 分布 {dict(sorted(ct.items()))}", flush=True)
        print(f"\n耗时 {time.time()-t0:.1f}s，可重构 {len(hits)}/{Q}", flush=True)
        if hits:
            import json
            (QC/'experiments/calib/quad_hits.json').write_text(json.dumps(hits, indent=1))
            print('已存 experiments/calib/quad_hits.json')



if __name__ == '__main__':
    main()
