"""实验前强制查重：给定关键词，返回「之前有没有做过 / 试过 / 否证过」。

用法（每次实验前必跑）：
    python3 src/check_before_experiment.py "7-bit QAT"

输出四部分：
  1. ledger.csv（130 条负面结果）里匹配的条目 + outcome + reopen_if
  2. docs/ 标题里匹配的文档（按编号）
  3. DATA_LEDGER.md 里匹配的行
  4. 结论：如果 ledger 里有 outcome=kill/null 且 reopen_if 不满足 → 明确报「不要做」

退出码：
  0 = 无冲突，可以做
  1 = 有冲突（已试过/已否证），需要重新论证 reopen_if
"""
import csv
import os
import re
import sys
from pathlib import Path

QC = Path(__file__).resolve().parent.parent
LEDGER = QC / 'data/raw/public_parts/mwc_ds/neg/ledger.csv'
DOCS = QC / 'docs'
DATA_LEDGER = QC / 'DATA_LEDGER.md'


def norm(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]+', ' ', str(s).lower())


def tokenize(q):
    """把查询拆成 token（支持中英文），并保留完整短语。"""
    q = q.strip()
    toks = [q.lower()]
    for part in re.split(r'[\s,;/+]+', q):
        p = part.strip().lower()
        if len(p) >= 2:
            toks.append(p)
    # 常见同义词扩展
    syn = {
        '7bit': ['brot 7', '7-bit', '7 bit', 'seven bit'],
        '7-bit': ['brot 7', '7bit', '7 bit'],
        'qat': ['quantisation-aware', 'quantization-aware', 'qat'],
        'gauge': ['gauge', 'rotation', 'isometr'],
        'refit': ['refit', 'retrain'],
    }
    extra = []
    for t in toks:
        for k, vs in syn.items():
            if k in t or t in k:
                extra.extend(vs)
    return sorted(set(toks + extra))


def search_ledger(toks):
    if not LEDGER.exists():
        return [], f'⚠️ ledger 不存在：{LEDGER}'
    rows = list(csv.DictReader(open(LEDGER, encoding='utf-8', errors='replace')))
    hits = []
    for r in rows:
        blob = norm(' '.join(str(v) for v in r.values()))
        score = sum(1 for t in toks if t and t in blob)
        if score >= 2 or (score >= 1 and len(toks) <= 2):
            hits.append((score, r))
    hits.sort(key=lambda x: -x[0])
    return hits, f'ledger 共 {len(rows)} 条，匹配 {len(hits)} 条'


# 通用词表：这些词单独出现不算「命中」（否则正文匹配噪声太大）
STOPWORDS = {
    '生成器', '电路', '方法', '优化', '方案', '实验', '结果', '问题', '分析',
    '测试', '验证', '实现', '设计', '改进', '尝试', '记录', '文档', '总结',
    'generator', 'circuit', 'method', 'optimize', 'test', 'verify',
}


def search_docs(toks):
    """搜 docs：标题（score≥1）+ 正文（命中 ≥1 个「非通用」token，或多 token）。

    2026-11-10 修正两处：
      ① 原来只搜标题 → 漏掉 docs/233/234（标题无「生成器」但正文有「从零造」）
      ② 正文门槛从「≥2 token」降到「≥1 个非停用 token」——查重宁可多报不可漏报
    """
    title_hits = []
    body_hits = []
    specific = [t for t in toks if t and t not in STOPWORDS and len(t) >= 2]
    for p in sorted(DOCS.glob('*.md')):
        title = p.stem.lower()
        score = sum(1 for t in toks if t and t in title)
        if score >= 1:
            title_hits.append((score, p.name))
            continue
        try:
            body = norm(p.read_text(encoding='utf-8', errors='replace'))
        except Exception:
            continue
        n_all = sum(1 for t in toks if t and t in body)
        n_spec = sum(1 for t in specific if t in body)
        if n_spec >= 1 or n_all >= 2:
            body_hits.append((max(n_all, n_spec), p.name))
    title_hits.sort(key=lambda x: -x[0])
    body_hits.sort(key=lambda x: -x[0])
    return title_hits, body_hits


def search_data_ledger(toks):
    if not DATA_LEDGER.exists():
        return []
    out = []
    for i, l in enumerate(DATA_LEDGER.read_text(encoding='utf-8', errors='replace').split('\n'), 1):
        lb = norm(l)
        if any(t for t in toks if t and t in lb):
            out.append((i, l.strip()[:140]))
    return out[:15]


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    query = ' '.join(sys.argv[1:])
    toks = tokenize(query)
    print('=' * 72)
    print(f'查询：{query}')
    print(f'token：{toks}')
    print('=' * 72)

    conflict = False

    # 1) ledger
    hits, msg = search_ledger(toks)
    ledger_missing = not LEDGER.exists()
    print(f'\n【1】负面结果台账（ledger.csv）—— {msg}')
    if ledger_missing:
        print('  🟠 降级：ledger 已丢失（2026-11-10 清理时删了 mwc_ds），下面「无匹配」不代表没做过')
        print('  ⇒ 必须同时看【2】的正文匹配，它现在覆盖 docs 全文')
    if hits:
        for score, r in hits[:8]:
            rid = r.get('id', '?')
            task = r.get('task', '?')
            mech = (r.get('mechanism') or '')[:80]
            out = r.get('outcome', '?')
            kn = (r.get('key_numbers') or '')[:100]
            ri = (r.get('reopen_if') or '')[:100]
            flag = '🔴' if out in ('kill', 'null') else '🟡'
            print(f'  {flag} {rid} [{task}] {mech}')
            print(f'      outcome={out}  key={kn}')
            print(f'      reopen_if={ri}')
            if out in ('kill', 'null'):
                conflict = True
    else:
        print('  ✅ 无匹配')

    # 2) docs（标题 + 正文）
    th, bh = search_docs(toks)
    print(f'\n【2】docs 标题匹配（{len(th)} 篇）')
    if th:
        for score, name in th[:10]:
            print(f'  {name}')
    else:
        print('  ✅ 无匹配')
    print(f'\n【2b】docs 正文匹配（{len(bh)} 篇，≥2 token 同现）')
    if bh:
        for score, name in bh[:12]:
            print(f'  {name}  (命中 {score} 个 token)')
        print('  ⚠️ 正文命中 = 这些文档里讨论过该方向，务必打开确认「是否已判死」')
    else:
        print('  ✅ 无匹配')

    # 3) DATA_LEDGER
    dl = search_data_ledger(toks)
    print(f'\n【3】DATA_LEDGER.md 匹配（{len(dl)} 行）')
    if dl:
        for i, l in dl[:10]:
            print(f'  L{i}: {l}')
    else:
        print('  ✅ 无匹配')

    # 4) 结论
    print('\n' + '=' * 72)
    if conflict:
        print('🔴 结论：**之前已试过/已否证 → 不要直接做**')
        print('   必须先在文档里写清：① 为什么这次不同（相对 reopen_if）② 新的机制是什么')
        print('   否则就是在重复失败（参考 docs/199）')
        print('=' * 72)
        return 1
    if ledger_missing and len(bh) >= 3:
        print(f'🟠 结论：**不能判定「没做过」** —— ledger 丢失，而正文命中 {len(bh)} 篇')
        print('   先逐个打开【2b】的文档，确认里面是否已判死；否则就是重复失败')
        print('=' * 72)
        return 2
    if len(bh) >= 5:
        print(f'🟠 结论：正文命中 {len(bh)} 篇，**很可能做过** → 先读【2b】再决定')
        print('=' * 72)
        return 2
    print('✅ 结论：无冲突，可以做')
    print('   ⚠️ 但仍要：① 算收益上限 ② 最小闭环 ③ 渐进验证')
    print('=' * 72)
    return 0


if __name__ == '__main__':
    sys.exit(main())
