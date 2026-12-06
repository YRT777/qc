"""批量「删 1 个 toffoli」搜索：1404 个变体，逐个跑官方 verifier。

为什么值得跑：
  1. 之前只试过「删一对」（7 对，全 FAIL），**没试过「删单个」**。
  2. worst/tol = 0.9993237，余量只剩 0.068% —— 所以大多数会 FAIL，但这是可量化的概率问题。
  3. verifier 2.15 秒/次 ⇒ 1404 次 = 47 分钟串行，并行可压到 12 分钟。这是真正的「用量堆」。

排序策略（先测最可能 PASS 的）：
  按「被删 CCX 的目标 wire 在之后的剩余使用次数」升序 —— 用得越少，影响越小。

产物：
  experiments/p3_del1/results.jsonl  每行一条 {idx, line, T, status, score, worst_tol}
  experiments/p3_del1/best.kmb       若找到 PASS，最佳候选

用法：
  python3 experiments/p3_del1/scan_del1.py [--limit 200] [--workers 4]
"""
from __future__ import annotations
import os, sys, io, re, json, argparse, subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
QREF = re.compile(r'^q(\d+)$')
OUTDIR = os.path.join(ROOT, 'experiments', 'p3_del1')


def qnums(ps):
    return [int(QREF.match(t).group(1)) for t in ps if QREF.match(t)]


def load(path):
    import kickmix as km
    c = km.Circuit.from_file(path)
    buf = io.StringIO()
    c.to_file(buf, format='kmx')
    ls = [l for l in buf.getvalue().split('\n')]
    ops = []
    for i, l in enumerate(ls):
        s = l.strip()
        if not s or s.startswith(('REGISTER', 'APPEND_TO_REGISTER', 'INFO_TAG')):
            continue
        p = s.split()
        ops.append((i, p[0], qnums(p[1:])))
    return c.num_qubits, ls, ops


def verify(path, max_x=300000):   # ⚠️ 30000 会假阳性！删门引入新误差点，必须 ≥300000 或全量
    cmd = [sys.executable, 'verifiers/invsqrt/verify_submission_invsqrt.py', path,
           '--max-x', str(max_x), '--shots-per-x', '1', '--batch-size', '4', '--max-workers', '2']
    r = subprocess.run(cmd, cwd=os.path.join(ROOT, 'data/raw'), capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {'status': 'ERR'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default=os.path.join(ROOT, 'submissions/candidate_v19_invsqrt95136/invsqrt.kmb'))
    ap.add_argument('--limit', type=int, default=200, help='先跑多少个（按影响升序）')
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--max-x', type=int, default=300000)
    a = ap.parse_args()
    os.makedirs(OUTDIR, exist_ok=True)

    Q, ls, ops = load(a.base)
    # 目标 wire 的剩余使用次数（从该 CCX 之后算起）
    use_after = {}
    for k, (i, op, ws) in enumerate(ops):
        if len(ws) < 3:
            continue
    # 统计每根 wire 的出现位置
    pos = defaultdict(list)
    for k, (i, op, ws) in enumerate(ops):
        for w in ws:
            pos[w].append(k)

    cands = []
    for k, (i, op, ws) in enumerate(ops):
        if op not in ('CCX', 'CCZ', 'CSWAP') or len(ws) < 3:
            continue
        tgt = ws[-1]
        rest = sum(1 for p in pos[tgt] if p > k)
        cands.append((rest, k, i, op, tuple(ws)))
    cands.sort()
    print(f"toffoli 总数 {len(cands)}，按「目标 wire 剩余使用次数」升序取前 {a.limit} 个")
    print(f"  最少前 5: {[(c[0], c[3], c[4]) for c in cands[:5]]}")

    base = verify(a.base)
    bscore = base.get('score')
    bT = base.get('max_toffoli_count')
    print(f"基线: status={base.get('status')} score={bscore:,.2f} T={bT} worst/tol={base.get('worst_error_over_tolerance'):.7f}\n")

    sel = cands[:a.limit]
    reslog = open(os.path.join(OUTDIR, 'results.jsonl'), 'a', encoding='utf-8')

    def one(args):
        idx, (rest, k, i, op, ws) = args
        keep = [l for j, l in enumerate(ls, 1) if j != i + 1]
        tmp = os.path.join('/tmp', f'_del1_{idx}.kmb')
        import kickmix as km
        c = km.Circuit('\n'.join(keep))
        c.to_file(tmp, format='kmb')
        T = int(c.operation_statistics().num_toffoli_like)
        r = verify(tmp, a.max_x)
        rec = {'idx': idx, 'line': i + 1, 'op': op, 'wires': list(ws), 'rest_use': rest,
               'T': T, 'status': r.get('status'), 'score': r.get('score'),
               'worst_tol': r.get('worst_error_over_tolerance'), 'worst_x': r.get('worst_x')}
        reslog.write(json.dumps(rec, ensure_ascii=False) + '\n'); reslog.flush()
        return rec

    npass = 0
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for n, rec in enumerate(ex.map(one, list(enumerate(sel))), 1):
            tag = 'PASS' if rec['status'] == 'PASS' else 'fail'
            if tag == 'PASS':
                npass += 1
                d = (rec['score'] - bscore) if rec.get('score') else None
                print(f"  ★ [{n}/{len(sel)}] 行{rec['line']} {rec['op']}{rec['wires']} T={rec['T']} "
                      f"*** PASS *** score={rec['score']:,.2f} Δ={d:+.2f}")
            elif n % 25 == 0:
                print(f"  [{n}/{len(sel)}] 已跑 {n}，PASS {npass}", flush=True)
    reslog.close()
    print(f"\n★ 完成：{len(sel)} 个变体，PASS {npass} 个")
    if npass == 0:
        print("  ⇒ 「删单个 toffoli」也全 FAIL。余量 0.068% 不足以吸收任何一次删除。")


if __name__ == '__main__':
    main()
