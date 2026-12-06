#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""frontier 监控：扫公开区的三题组件，按 cost 排序，指出「比我们现役更好的」。

用法：
    python3 src/watch_frontier.py                 # 只扫本地已有文件
    python3 src/watch_frontier.py --download      # 先把最近更新的 QCC 数据集拉下来再扫
    python3 src/watch_frontier.py --top 8

为什么要它：
    QCC 的公开 frontier 每 1–2 天动一次（11-10 25.23786 → 11-11 25.33133）。
    手工「下载-比 Toffoli-拼」会漏（同一任务不同 loader 能差 0.087%，见 docs/281）。
    这个脚本把「扫 + 比价 + 报 GM」做成一条命令。
"""
from __future__ import annotations
import argparse, glob, hashlib, json, os, subprocess, sys
from pathlib import Path

QC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(QC / 'data/raw/verifiers/invsqrt'))

# 三个任务的归一化常数（官方）
K_INV = 2076774.233715282
K_DQI = 24439463583672.93
K_CHEM = 3355599588.3155375
R_DQI = 1.1912604648115832      # repetition factor（报价里已含时不要重复乘）


def sha8(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 22), b''):
            h.update(c)
    return h.hexdigest()[:8]


def scan_invsqrt():
    import kickmix as km
    rows = []
    for p in glob.glob(str(QC / 'data/raw/public_parts/**/*invsqrt*.kmb'), recursive=True):
        try:
            c = km.Circuit.from_file(p)
            st = c.operation_statistics()
            rows.append(dict(path=p, sha=sha8(Path(p)), Q=c.num_qubits,
                             T=st.num_toffoli_like, size=os.path.getsize(p)))
        except Exception:
            pass
    return sorted(rows, key=lambda r: (r['T'], r['Q']))


def scan_dqi():
    import kickmix as km
    rows = []
    for p in glob.glob(str(QC / 'data/raw/public_parts/**/dqi*.kmb'), recursive=True):
        if os.path.getsize(p) < 100e6:
            continue
        try:
            c = km.Circuit.from_file(p)
            st = c.operation_statistics()
            rows.append(dict(path=p, sha=sha8(Path(p)), Q=c.num_qubits,
                             T=st.num_toffoli_like, size=os.path.getsize(p)))
        except Exception:
            pass
    return sorted(rows, key=lambda r: (r['T'], r['Q']))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--download', action='store_true', help='先拉最近更新的 QCC 数据集')
    ap.add_argument('--top', type=int, default=6)
    a = ap.parse_args()

    if a.download:
        print('=== 拉取最近更新的 QCC 数据集 ===')
        try:
            out = subprocess.run([os.path.expanduser('~/miniforge3/bin/kaggle'),
                                  'datasets', 'list', '-s', 'qcc', '--sort-by', 'updated'],
                                 capture_output=True, text=True, timeout=600).stdout
            print(out[:1200])
        except Exception as e:
            print('  列取失败:', e)
        print('  ⇒ 需要下载哪个就手动 kaggle datasets download <ref> -p data/raw/public_parts/<tag> --unzip')

    print('\n=== invsqrt（按静态 Toffoli 升序）===')
    rows = scan_invsqrt()
    print(f"{'T':>6} {'Q':>4} {'sha8':>10} {'MB':>6}  路径")
    for r in rows[:a.top]:
        print(f"{r['T']:>6} {r['Q']:>4} {r['sha']:>10} {r['size']/1e6:>6.2f}  {r['path'].split('public_parts/')[-1]}")

    print('\n=== dqi（按静态 Toffoli 升序；注意 cost 还要看 repetition factor）===')
    rows = scan_dqi()
    print(f"{'T':>9} {'Q':>4} {'sha8':>10} {'MB':>7}  路径")
    for r in rows[:a.top]:
        print(f"{r['T']:>9} {r['Q']:>4} {r['sha']:>10} {r['size']/1e6:>7.1f}  {r['path'].split('public_parts/')[-1]}")

    print('\n=== 提醒 ===')
    print('  • 比价必须用「同一份快照、同一套 seed」的 cost（不同 seed 可差 0.23%，见 docs/283）')
    print('  • dfthcsos 要跑官方 verify.py 才知道 score（= lambda_eff × T × Q）')
    print('  • 现役最优：invsqrt 6c6a734d(93,863.36) / dqi cd71c482(373,844,716,975) / chem 298,600,061.56')


if __name__ == '__main__':
    main()
