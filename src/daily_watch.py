#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""daily_watch.py —— 公开区跟版哨兵。

作用：把「跟版」从「靠人记得查」变成「一条命令 + 有变化才报」。

流程：
  1. 列出 kaggle 上所有 qcc 数据集，按更新时间的倒序
  2. 跳过已处理过的（记录在 data/watch_state.json）
  3. 下载新包，探测里面的 invsqrt / dqi / chem 组件
  4. 用成本公式比价，打印「比现状好多少」
  5. 只在新包优于现状时才建议提交（退出码 0 = 有发现，1 = 无）

用法：
    python3 src/daily_watch.py            # 只报告
    python3 src/daily_watch.py --apply    # 报告 + 把更好的组件落到 experiments/watch_best/
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

QC = Path('/Users/yurentao/Documents/分析/kaggle/QC')
STATE = QC / 'data/watch_state.json'
PARTS = QC / 'data/raw/public_parts'
KAGGLE = Path.home() / 'miniforge3/bin/kaggle'

# 现状基线（按需更新）
BEST = {
    'invsqrt': {'Q': 46, 'T': 1552, 'sha': '9c708f7b'},
    'dqi': {'Q': 889, 'T': 383414, 'sha': 'eae396ba'},
    'chem': {'score': 295131129.36, 'T': 14738},
}


def sh(cmd, timeout=1200):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def list_datasets():
    r = sh([str(KAGGLE), 'datasets', 'list', '-s', 'qcc', '--sort-by', 'updated'], 300)
    rows = []
    for line in r.stdout.splitlines()[2:]:
        parts = line.split()
        if len(parts) >= 4 and '/' in parts[0]:
            rows.append({'ref': parts[0], 'updated': parts[3] + ' ' + parts[4] if len(parts) > 4 else parts[3]})
    return rows


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {'seen': {}}


def save_state(st):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, indent=1))


def probe(path: Path):
    """探测一个目录里的组件，返回 {task: {...}}"""
    import kickmix as km
    out = {}
    cand = {
        'invsqrt': ['invsqrt.kmb', 'invsqrt.kmb.xz'],
        'dqi': ['dqi.kmb', 'dqi.kmb.xz'],
    }
    for task, names in cand.items():
        for n in names:
            p = path / n
            if not p.exists():
                continue
            if p.suffix == '.xz':
                # 大文件不在这里解压，只记录存在
                out[task] = {'xz': str(p), 'size': p.stat().st_size}
            else:
                try:
                    c = km.Circuit.from_file(p)
                    out[task] = {'Q': c.num_qubits,
                                 'T': c.operation_statistics().num_toffoli_like,
                                 'file': str(p)}
                except Exception as e:
                    out[task] = {'error': str(e)}
    return out


def verdict(task, info):
    """返回 (是否更好, 描述)"""
    b = BEST.get(task)
    if not b or 'Q' not in info:
        return None, '无法比较（缺 Q/T）'
    if task == 'invsqrt':
        # cost = Q * (T_mean + rot)，用 T 代理
        old = b['Q'] * b['T']
        new = info['Q'] * info['T']
    else:  # dqi: R * Q^2 * T
        old = b['Q'] ** 2 * b['T']
        new = info['Q'] ** 2 * info['T']
    ratio = old / new
    return ratio > 1.001, f'{ratio:.4f}× （{info["Q"]}Q/{info["T"]:,}T vs 基线 {b["Q"]}Q/{b["T"]:,}T）'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--limit', type=int, default=6)
    a = ap.parse_args()

    st = load_state()
    rows = list_datasets()
    new = [r for r in rows if r['ref'] not in st['seen']][:a.limit]
    print(f'公开区共 {len(rows)} 个 qcc 数据集；未处理过的 {len(new)} 个')
    if not new:
        print('⇒ 没有新包。')
        return 1

    found = []
    for r in new:
        ref = r['ref']
        tag = 'd_' + ref.replace('/', '_')
        dest = PARTS / tag
        print(f'\n--- {ref}（{r["updated"]}）')
        if not dest.exists():
            res = sh([str(KAGGLE), 'datasets', 'download', ref, '-p', str(dest), '--unzip'])
            if res.returncode != 0:
                print('   下载失败:', res.stderr[-200:])
                continue
        info = probe(dest)
        for task, i in info.items():
            ok, desc = verdict(task, i)
            mark = '★更好' if ok else ('≈持平' if ok is False else '?')
            print(f'   {task:<8} {mark}  {desc}')
            if ok:
                found.append((task, ref, i))
        st['seen'][ref] = r['updated']

    save_state(st)
    if found:
        print('\n=== 有更好的组件 ===')
        for task, ref, i in found:
            print(f'  {task}: {ref} → {i}')
            if a.apply:
                dst = QC / 'experiments/watch_best' / task
                dst.mkdir(parents=True, exist_ok=True)
                src = Path(i.get('file') or i.get('xz'))
                (dst / src.name).write_bytes(src.read_bytes())
                print(f'     已复制到 {dst}')
        return 0
    print('\n⇒ 新包都没有优于现状。')
    return 1


if __name__ == '__main__':
    sys.exit(main())
