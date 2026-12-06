"""结案审计：凡是写了「关闭/判死/作废」的结论，必须写明 baseline = <对象>:<口径>。

为什么要有：2026-12-06 一天内三次「分母错」——
  525 说「差 4 个 CCX」，526 说「差 29%」，两次都拿错了基线；
  491 的 ×2 也是同类。
铁律：结论可以不成立，但必须写清和谁比、什么口径。

用法：
  python3 src/check_baseline.py            # 扫最近 60 篇
  python3 src/check_baseline.py 30         # 扫最近 30 篇
"""
import re
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / 'docs'
VERDICT = re.compile(r'(关闭|关掉|判死|作废|可以关|这条线.*关)')
# 比较句才是分母错发生的地方：写了「差 X%」「X 倍」「省 X%」就必须交代和谁比
COMPARE = re.compile(r'(差\s*\d|省\s*\d|\d+(?:\.\d+)?\s*[%×倍])')
BASELINE = re.compile(r'baseline\s*[=:：]\s*(.+)', re.I)
CIRC = re.compile(r'([A-Za-z0-9_\-]+\.(?:kmx|kmb))')


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    files = sorted(DOCS.glob('[0-9][0-9][0-9]_*.md'))[-limit:]
    bad = []
    for f in files:
        txt = f.read_text(encoding='utf-8', errors='replace')
        hit = VERDICT.search(txt) or COMPARE.search(txt)
        if not hit:
            continue
        m = BASELINE.search(txt)
        if m:
            decl = set(CIRC.findall(m.group(1)))
            if decl:
                rest = txt[:m.start()] + txt[m.end():]
                used = set(CIRC.findall(rest))
                if not (decl & used):
                    bad.append((f.name, txt[:m.start()].count('\n') + 1,
                                'baseline 声明的电路 %s 在正文里没出现（跨电路比较）' % '/'.join(decl)))
                    continue
            continue
        line = txt[:hit.start()].count('\n') + 1
        bad.append((f.name, line, hit.group(1)))
    print(f'扫了 {len(files)} 篇，有结论但缺 baseline 的 {len(bad)} 篇')
    for name, ln, kw in bad[:15]:
        print(f'  {name}  第{ln}行 含「{kw}」')


if __name__ == '__main__':
    main()
