"""QC 项目 · 30 秒体检（开工第一步）。

为什么要有这个脚本：
  上下文会被压缩，模型记忆不可靠。所有项目状态必须从文件读，不能凭记忆。
  但这个项目有 200+ 篇文档 + 5 个索引，人工核对必漏（11-05 / 11-07 两次都栽在这）。
  所以把「查」变成一个命令：一条命令输出 现状 / 待做 / 索引是否同步 / 告警。

用法：
  python3 src/status.py            # 摘要
  python3 src/status.py -v         # 附最近 15 篇文档

⚠️ 不要用 shell `grep` 查本项目的中文 .md —— 它会静默返回空（PITFALL F08）。
   本脚本用 Python str.count() / re，不用 grep。
"""
from __future__ import annotations
import os, re, sys, glob, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

WARN = []


def read(p):
    try:
        return open(p, encoding='utf-8', errors='replace').read()
    except FileNotFoundError:
        return ''


def line(title):
    print(f'\n{"="*72}\n{title}\n{"="*72}')


def doc_numbers():
    """docs/ 下所有 NN_*.md 的编号（含重复与缺号）。"""
    nums = {}
    for p in glob.glob('docs/*.md'):
        m = re.match(r'(\d+)_', os.path.basename(p))
        if m:
            nums.setdefault(int(m.group(1)), []).append(os.path.basename(p))
    return nums



def scan_new_parts():
    """扫 data/raw/public_parts 里有没有「和 v18 不同」的零件（防漏掉跟版机会）。

    2026-11-08 的教训：status.py 第一版只查索引同步，没查「公开区有没有新零件」，
    结果当天早上 ozertuu 放出 invsqrt 95,492（比 v18 好 2.31%）差点被漏掉
    （靠另一个 auto_track 脚本才发现）。
    """
    import hashlib, glob
    line('0. 新零件扫描（防漏跟版）')
    # 基准 = submissions/ 下编号最大的那一版（不硬编码，否则会一直拿旧版本比）
    # 版本目录形如 v18 / candidate_v19_xxx，按里面的版本号排序取最大
    def _vnum(d):
        m = re.search(r'(?:^|_)v(\d+)', d)
        return int(m.group(1)) if m else -1
    vers = sorted((d for d in os.listdir('submissions') if _vnum(d) > 0),
                  key=_vnum)
    REFDIR = os.path.join('submissions', vers[-1]) if vers else 'submissions/v18'
    print(f'  基准版本: {REFDIR}')
    base = {}
    for name in ('invsqrt.kmb', 'dqi.kmb'):
        p = os.path.join(REFDIR, name)
        if os.path.exists(p):
            base[name] = hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]
            print(f'  基准 {name:12s} sha={base[name]}')
    if not base:
        WARN.append(f'{REFDIR} 缺零件，无法做新零件比对')
        return

    # invsqrt 小（0.5 MB），可以全扫并比静态 T
    try:
        import kickmix as km
    except Exception:
        km = None
    best = None
    n_diff = 0
    for q in glob.glob('data/raw/public_parts/**/invsqrt.kmb', recursive=True):
        h = hashlib.sha256(open(q, 'rb').read()).hexdigest()[:16]
        if h == base.get('invsqrt.kmb'):
            continue
        n_diff += 1
        if km is None:
            continue
        try:
            c = km.Circuit.from_file(q)
            T = int(c.operation_statistics().num_toffoli_like)
            if best is None or T < best[0]:
                best = (T, c.num_qubits, q, h)
        except Exception:
            pass
    # 基准版自己的静态 T
    try:
        c0 = km.Circuit.from_file(os.path.join(REFDIR, 'invsqrt.kmb'))
        T0 = int(c0.operation_statistics().num_toffoli_like)
        Q0 = c0.num_qubits
    except Exception:
        T0 = Q0 = None

    # ⚠️ 只在 Q <= Q0 的候选里挑最小 T —— 否则 63-qubit 的低 T 版会把 62-qubit 的真机会淹掉
    if T0 and km is not None:
        best_le = None
        for q in glob.glob('data/raw/public_parts/**/invsqrt.kmb', recursive=True):
            try:
                c = km.Circuit.from_file(q)
                if c.num_qubits > Q0:
                    continue
                T = int(c.operation_statistics().num_toffoli_like)
                if best_le is None or T < best_le[0]:
                    best_le = (T, c.num_qubits, q)
            except Exception:
                pass
        if best_le and best_le[0] < T0:
            print(f'  ★ Q<={Q0} 里最省: {best_le[0]} Toffoli @ Q={best_le[1]}（基准 {T0}）')
            print(f'    {best_le[2]}')
            WARN.append(f'公开区有更省的 invsqrt（Q<={Q0}, 静态 T {best_le[0]} < {T0}）：{best_le[2]}')
    print(f'  公开区 invsqrt 中与基准不同的: {n_diff} 个')
    if best and T0:
        print(f'  其中静态 T 最小: {best[0]} Toffoli @ Q={best[1]}  (基准 {T0} @ Q={Q0})')
        print(f'    {best[2]}')
        if best[0] < T0 and best[1] <= Q0:
            WARN.append(f'公开区有更省的新 invsqrt（静态 T {best[0]} < {T0}）：{best[2]}')

    # dqi 文件大（500 MB），只比 sha 数量
    n_dqi = 0
    for q in glob.glob('data/raw/public_parts/**/dqi.kmb', recursive=True):
        h = hashlib.sha256(open(q, 'rb').read()).hexdigest()[:16]
        if h != base.get('dqi.kmb'):
            n_dqi += 1
    print(f'  公开区 dqi 中与基准不同的: {n_dqi} 个（未逐个计价，文件太大）')


def main():
    verbose = '-v' in sys.argv
    scan_new_parts()

    # ---------- 1. 现状 ----------
    line('1. 现状（从 DATA_LEDGER.md 读，不凭记忆）')
    led = read('DATA_LEDGER.md')
    if not led:
        WARN.append('DATA_LEDGER.md 不存在')
    for pat, label in [
        (r'榜首[^\n]*?(\d{2}\.\d{3,})', '榜首分数'),
        (r'24\.94\d*', '我们 LB'),
        (r'28\.82853|29\.3\d+', '榜单数字'),
    ]:
        hits = re.findall(pat, led)
        if hits:
            print(f'  {label:10s}: {hits[:3]}')
    if '29.30' not in led and '29.30100' not in led:
        WARN.append('DATA_LEDGER 里没有最新榜首 29.30100')

    # 最近提交
    subs = sorted(d for d in os.listdir('submissions') if re.match(r'v\d+', d)) if os.path.isdir('submissions') else []
    print(f'  submissions 版本数: {len(subs)}  最新: {subs[-3:] if subs else "无"}')

    # ---------- 2. 文档与索引同步 ----------
    line('2. 文档 / 索引同步（最容易坏的一环）')
    nums = doc_numbers()
    mx = max(nums) if nums else 0
    dup = {k: v for k, v in nums.items() if len(v) > 1}
    missing = [i for i in range(1, mx + 1) if i not in nums]
    print(f'  docs 最大编号: {mx}   实际文件数: {sum(len(v) for v in nums.values())}')
    print(f'  重复编号: {sorted(dup) if dup else "无"}')
    print(f'  缺号: {len(missing)} 个（{missing[:10]}{" ..." if len(missing) > 10 else ""}）')
    if dup:
        WARN.append(f'docs 编号重复: {sorted(dup)}')

    idx = read('docs/INDEX.md')
    absent = [n for n in sorted(nums) if n >= mx - 12 and f'[{n}]' not in idx and f'({n}_' not in idx]
    print(f'  docs/INDEX.md 未收录（最近 12 篇里）: {absent if absent else "无"}')
    if absent:
        WARN.append(f'docs/INDEX.md 落后，缺 {absent}')

    reg = read('registry/实验版本登记簿.md')
    v_absent = [v for v in subs if v not in reg]
    print(f'  registry 未登记的提交版本: {v_absent if v_absent else "无"}')
    if v_absent:
        WARN.append(f'registry 提交表落后，缺 {v_absent}')

    st = read('00_思路档案/04_当前状态与下一步.md')
    m = re.search(r'最后更新[：:]\s*([0-9\- :]+)', st)
    upd = m.group(1).strip() if m else '未标注'
    print(f'  00_思路档案/04 最后更新: {upd}')
    if upd < '2026-11-07':
        WARN.append(f'00_思路档案/04 落后（{upd}），它写着「每次会话开头必读」')

    # ---------- 3. 待做 / 未决 ----------
    line('3. 待做与未决（从 registry 扫 ⬜）')
    todo = re.findall(r'\|\s*(E\d+)\s*\|([^|]{0,60})\|[^\n]*?⬜\s*待做', reg)
    if todo:
        for eid, name in todo:
            print(f'  {eid}  {name.strip()}')
    else:
        print('  无 ⬜ 待做')

    # ---------- 4. 最近文档 ----------
    if verbose:
        line('4. 最近 15 篇文档')
        items = sorted(((n, v[0]) for n, v in nums.items()), reverse=True)[:15]
        for n, f in items:
            print(f'  {n:>3}  {f}')
    else:
        line('4. 最近 8 篇文档（-v 看 15 篇）')
        items = sorted(((n, v[0]) for n, v in nums.items()), reverse=True)[:8]
        for n, f in items:
            print(f'  {n:>3}  {f}')


    # 最近 60 分钟内新增的文档（防「并行会话重复劳动」）
    import time as _t
    now=_t.time(); recent=[]
    for q in glob.glob('docs/*.md'):
        try:
            age=(now-os.path.getmtime(q))/60
        except Exception: continue
        if age<=60: recent.append((age, os.path.basename(q)))
    if recent:
        recent.sort()
        print(f'  ⚠️ 最近 60 分钟内新增/改动的文档 {len(recent)} 篇：')
        for age,f in recent[:6]:
            print(f'      {age:5.1f} 分钟前  {f}')
        WARN.append(f'有 {len(recent)} 篇刚生成的文档 —— 若你正要写新文档，先看它们（可能是并行会话已做过）')

    # ---------- 5. 告警 ----------
    line('5. ⚠️ 告警（必须处理，否则下次开工必然读错状态）')
    if WARN:
        for w in WARN:
            print(f'  🔴 {w}')
    else:
        print('  ✅ 索引全部同步')

    print(f'\n体检完成 {datetime.datetime.now():%Y-%m-%d %H:%M:%S}')
    print('下一步：python3 src/check_before_experiment.py "<实验关键词>"  # 查重')
    return 1 if WARN else 0


if __name__ == '__main__':
    sys.exit(main())
