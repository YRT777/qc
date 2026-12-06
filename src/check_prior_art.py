#!/usr/bin/env python3
"""查重：一条命令搜遍我自己的全部历史（证据）。

用法：
    python3 src/check_prior_art.py "BM 解码器" "dqi" "写电路"

为什么要有这个工具：
    2026-11-15 重写 GF 乘法器，做到 144 CCX —— 而 src/thc/gf12_karatsuba3.py 里 108 的版本躺了一个月。
    2026-11-16 提议「从零写 dqi 解码器」—— 而 src/thc/ 里有 5 个 bm_*.py（虽是 GF(2^4) 玩具），
              且「C 更新共享」那条洞察就写在 bm_circuit.py 的 docstring 里。
    ⇒ 纪律写在 md 里没用。必须是命令。
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIRS = [
    ('src/thc/', ROOT / 'src' / 'thc', '*.py'),
    ('src/', ROOT / 'src', '*.py'),
    ('experiments/', ROOT / 'experiments', '*.py'),
    ('docs/', ROOT / 'docs', '*.md'),
    ('ARCHIVE/', ROOT / 'ARCHIVE', '*.md'),
    ('kb/', ROOT / 'kb', '*.md'),
]


def search(kw):
    hits = []
    for label, d, pat in DIRS:
        if not d.exists():
            continue
        try:
            r = subprocess.run(
                ['grep', '-rli', '--include=' + pat, kw, str(d)],
                capture_output=True, text=True, timeout=60)
            for line in r.stdout.strip().split('\n'):
                if line:
                    p = Path(line)
                    hits.append((label, str(p.relative_to(ROOT))))
        except Exception:
            pass
    return hits


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        print('示例: python3 src/check_prior_art.py "BM" "解码器"')
        return
    kws = sys.argv[1:]
    allhits = {}
    for kw in kws:
        hits = search(kw)
        print(f'\n=== "{kw}" 命中 {len(hits)} 处 ===')
        for label, p in hits[:25]:
            print(f'  [{label}] {p}')
        if len(hits) > 25:
            print(f'  … 还有 {len(hits)-25} 处')
        for _, p in hits:
            allhits[p] = allhits.get(p, 0) + 1
    if allhits:
        print('\n=== 命中最多关键词的文件（按相关度）===')
        for p, c in sorted(allhits.items(), key=lambda x: -x[1])[:12]:
            print(f'  {c}/{len(kws)}  {p}')
        print('\n⚠️ 动手前必须打开相关度最高的那 3 个文件读一遍。')


if __name__ == '__main__':
    main()
