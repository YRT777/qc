#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""atlas_watch.py —— 用 atlas 的每日快照做跟版（比只看 dataset 广）。

atlas 每天重扫 155 个公开 notebook + 3 个 dataset，把**公开区出现的所有电路**收进
circuits.csv / families.csv。所以「跟版」最有效的做法是：

  1. 下最新 atlas
  2. 按题扫出「比我们现状更好」的条目
  3. 报出来（附 sha 与作者）

用法：
    python3 src/atlas_watch.py            # 只报告
    python3 src/atlas_watch.py --update   # 先重新下载 atlas 再报告
"""
from __future__ import annotations
import argparse, csv, subprocess, sys
from pathlib import Path

QC = Path('/Users/yurentao/Documents/分析/kaggle/QC')
ATLAS = QC / 'data/raw/public_parts/d_asteriospanoras_qcc-circuit-atlas'
KAGGLE = Path.home() / 'miniforge3/bin/kaggle'

# 现状（2026-11-15 实测）
BEST = {
    'invsqrt': {'Q': 46, 'T': 1550, 'cost': 78673.12, 'sha': 'mason v5'},
    'dqi': {'Q': 889, 'T': 382600.4, 'cost': 360224025977.0, 'sha': 'ahoirg eae396ba'},
    'chem': {'T': 14738, 'Q': 427, 'cost': 295131129.36, 'sha': 'heliosli 11015'},
}


def download():
    print('下载最新 atlas …', flush=True)
    r = subprocess.run([str(KAGGLE), 'datasets', 'download',
                        'asteriospanoras/qcc-circuit-atlas', '-p', str(ATLAS), '--unzip'],
                       capture_output=True, text=True, timeout=1700)
    return r.returncode == 0


def scan_invsqrt():
    rows = [r for r in csv.DictReader(open(ATLAS / 'circuits.csv', encoding='utf-8'))
            if r['task'] == 'invsqrt' and r['toffoli_static'].strip()]
    q46 = [r for r in rows if r['qubits'] == '46']
    q46.sort(key=lambda r: int(r['toffoli_static']))
    print(f"\ninvsqrt: 共 {len(rows)} 条，其中 Q=46 有 {len(q46)} 条")
    for r in q46[:5]:
        t = int(r['toffoli_static'])
        mark = ' ★' if t < BEST['invsqrt']['T'] else ''
        print(f"  T={t:>5} sha={r['sha12']} {r['author'][:22]}{mark}")
    better = [r for r in q46 if int(r['toffoli_static']) < BEST['invsqrt']['T']]
    return ('invsqrt', better)


def scan_chem():
    rows = list(csv.DictReader(open(ATLAS / 'families.csv', encoding='utf-8')))
    ok = [r for r in rows if r['n_loaders'] == '15'
          and r['angle_ks'] == ';'.join(str(i) for i in range(15))
          and r['toffoli_static_sum'].strip()]
    ok.sort(key=lambda r: int(r['toffoli_static_sum']))
    print(f"\nchem: 完整家族 {len(ok)} 个")
    for r in ok[:5]:
        t = int(r['toffoli_static_sum'])
        mark = ' ★' if t < 4038 else ''
        print(f"  T_sum={t:>5} npz={r['npz_sha12']} {r['family_id'][:36]}{mark}")
    better = [r for r in ok if int(r['toffoli_static_sum']) < 4038]
    return ('chem', better)


def scan_dqi():
    rows = [r for r in csv.DictReader(open(ATLAS / 'circuits.csv', encoding='utf-8'))
            if r['task'] == 'dqi' and r['qubits'].strip() and r['toffoli_static'].strip()]
    rows.sort(key=lambda r: int(r['qubits']) ** 2 * int(r['toffoli_static']))
    print(f"\ndqi: 共 {len(rows)} 条（按 Q²T 排）")
    base = BEST['dqi']['Q'] ** 2 * BEST['dqi']['T']
    for r in rows[:5]:
        c = int(r['qubits']) ** 2 * int(r['toffoli_static'])
        mark = ' ★' if c < base else ''
        print(f"  Q={r['qubits']:>4} T={int(r['toffoli_static']):>9,} Q²T={c:,.0f} sha={r['sha12']}{mark}")
    better = [r for r in rows if int(r['qubits']) ** 2 * int(r['toffoli_static']) < base]
    return ('dqi', better)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--update', action='store_true')
    a = ap.parse_args()
    if a.update:
        if not download():
            print('下载失败，用本地快照'); 
    found = []
    for fn in (scan_invsqrt, scan_chem, scan_dqi):
        task, better = fn()
        if better:
            found.append((task, better[:3]))
    print()
    if found:
        print('=== 有比现状更好的条目 ===')
        for task, items in found:
            for r in items:
                print(f"  {task}: {r.get('sha12') or r.get('npz_sha12')} {r.get('author','')} "
                      f"T={r.get('toffoli_static') or r.get('toffoli_static_sum')}")
        return 0
    print('⇒ 公开区没有比现状更好的条目。')
    return 1


if __name__ == '__main__':
    sys.exit(main())
