"""逐个累积删除「可消的 CCX 对」，用 2 秒官方 verifier 验证。

判据（本脚本用的）：
  同一 CCX 三元组 (a,b,c) 出现两次，且两次之间目标 wire c 既没被写也没被读
  ⇒ 候选「可消对」。

但严格来说，控制位 a、b 在中间若被改写，第二此就不是撤销第一次。
所以**不靠推理，靠 verifier 判**：逐个删除 → 跑官方 verifier → PASS 才算数。

用法：python3 try_dedup.py [--base path] [--max-x 30000]
"""
import subprocess, sys, os, io, json, re
from collections import defaultdict
import kickmix as km

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
QREF = re.compile(r'^q(\d+)$')
CTRL = {'CX', 'CCX', 'CCZ'}
READ = {'CZ', 'Z', 'Z_POW'}
W1 = {'X', 'R', 'HMR'}
BOTH = {'SWAP', 'CSWAP'}


def wires(ps):
    return [int(QREF.match(t).group(1)) for t in ps if QREF.match(t)]


def rw(op, ws):
    if op in CTRL and len(ws) >= 2:
        return set(ws[:-1]), {ws[-1]}
    if op in READ:
        return set(ws), set()
    if op in W1:
        return set(), set(ws)
    if op in BOTH:
        return set(ws), set(ws)
    return set(), set()


def load_lines(path):
    c = km.Circuit.from_file(path)
    buf = io.StringIO()
    c.to_file(buf, format='kmx')
    return [l for l in buf.getvalue().split('\n')]


def find_pairs(lines):
    """返回 [(line_a, line_b, triple)]，1-based 行号。"""
    ops = []
    for i, l in enumerate(lines):
        s = l.strip()
        if not s or s.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
            continue
        p = s.split()
        ops.append((i, p[0], wires(p[1:])))
    pos = defaultdict(list)
    for k, (i, op, ws) in enumerate(ops):
        if op == 'CCX' and len(ws) == 3:
            pos[tuple(ws)].append(k)
    out = []
    for key, ks in pos.items():
        tgt = key[2]
        for a, b in zip(ks, ks[1:]):
            r = set(); w = set()
            for k in range(a + 1, b):
                rr, ww = rw(ops[k][1], ops[k][2])
                r |= rr; w |= ww
            if tgt in w or tgt in r:
                continue
            out.append((ops[a][0] + 1, ops[b][0] + 1, key))
    return out, len([1 for i, op, ws in ops if op in ('CCX', 'CCZ', 'CSWAP')])


def verify(path, max_x=30000):
    cmd = [sys.executable, 'verifiers/invsqrt/verify_submission_invsqrt.py', path,
           '--max-x', str(max_x), '--shots-per-x', '1', '--batch-size', '4', '--max-workers', '2']
    r = subprocess.run(cmd, cwd=os.path.join(ROOT, 'data/raw'), capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {'status': 'ERR', 'raw': (r.stdout or r.stderr)[:300]}


def build(lines, drop_lines):
    keep = [l for i, l in enumerate(lines, 1) if i not in drop_lines]
    c = km.Circuit('\n'.join(keep))
    out = '/tmp/_dedup.kmb'
    c.to_file(out, format='kmb')
    st = c.operation_statistics()
    return out, c.num_qubits, int(st.num_toffoli_like)


def main():
    base = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else \
        os.path.join(ROOT, 'submissions/candidate_v19_invsqrt95136/invsqrt.kmb')
    b0 = verify(base)
    print(f"基线: status={b0['status']} score={b0.get('score', 0):,.2f} T={b0.get('max_toffoli_count')}")
    base_score = b0.get('score')
    base_T = b0.get('max_toffoli_count')

    lines = load_lines(base)
    pairs, ntof = find_pairs(lines)
    print(f"\n候选可消对: {len(pairs)}  （静态 T = {base_T}）\n")

    drop = set()
    ok = 0
    for idx, (la, lb, key) in enumerate(pairs, 1):
        drop.add(la); drop.add(lb)
        out, Q, T = build(lines, drop)
        r = verify(out)
        tag = 'PASS' if r.get('status') == 'PASS' else 'FAIL'
        sc = r.get('score')
        d = (sc - base_score) if (sc is not None and base_score) else None
        print(f"  [{idx}/{len(pairs)}] 删 行{la},{lb} {key}  →  T={T}  {tag}"
              + (f"  score={sc:,.2f}  Δ={d:+.2f}" if d is not None else ''))
        if tag != 'PASS':
            drop.discard(la); drop.discard(lb)      # 回退这一对
        else:
            ok += 1
    print(f"\n★ 最终：保留下来的可删对 {ok} 对，删掉 {len(drop)} 行")
    if drop:
        out, Q, T = build(lines, drop)
        final = '/tmp/_dedup_best.kmb'
        os.replace(out, final)
        r = verify(final)
        print(f"  产物: {final}  Q={Q} 静态T={T}")
        print(f"  验证: status={r.get('status')} score={r.get('score', 0):,.2f} "
              f"Δ={(r.get('score',0)-base_score):+.2f}")
    else:
        print("  ⇒ 一对都没通过，等价/近等价层面确实没有可删的")


if __name__ == '__main__':
    main()
