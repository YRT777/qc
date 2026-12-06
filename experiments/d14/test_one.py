"""单区间移动测试：把指定区间搬到空闲槽，重建 + 全量验证，报告 PASS/FAIL。"""
import sys, re, collections, subprocess
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src')
from symexec import load_kmx_ops
from one_iv import load, move_one

QC = '/Users/yurentao/Documents/分析/kaggle/QC'


def free_slot(iv, s, e, exclude_wire, slots=range(0, 22)):
    out = []
    for c in slots:
        busy = False
        for (a, b) in iv.get(c, []):
            if not (b < s or a > e):
                busy = True; break
        if not busy and c != exclude_wire:
            out.append(c)
    return out


def test(wire, s, e, slot, tag):
    head, parsed, iv = load()
    kmx = f'/tmp/one_{tag}.kmx'
    move_one(head, parsed, wire, s, e, slot, kmx)
    import kickmix as km
    kmb = f'/tmp/one_{tag}.kmb'
    try:
        c = km.Circuit.from_file(kmx); c.to_file(kmb, format='kmb')
    except Exception as ex:
        return f'建不起来({type(ex).__name__})'
    r = subprocess.run([sys.executable, f'{QC}/src/fast_verify2.py', kmb, '--all', '--workers', '8'],
                       capture_output=True, text=True, timeout=600)
    for line in r.stdout.splitlines():
        if '结果' in line:
            return line.strip()
    return r.stdout[-200:] + r.stderr[-200:]


if __name__ == '__main__':
    head, parsed, iv = load()
    cand = []
    for w, lst in iv.items():
        if w < 22:
            continue
        for (s, e) in lst:
            cand.append((e - s, w, s, e))
    cand.sort()
    tested = 0
    for L, w, s, e in cand:
        if tested >= 6:
            break
        fl = free_slot(iv, s, e, w)
        if not fl:
            continue
        slot = fl[0]
        res = test(w, s, e, slot, f'{w}_{s}')
        print(f"len={L:>5} q{w} [{s},{e}] → q{slot}: {res}", flush=True)
        tested += 1
