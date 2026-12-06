"""在 MEMORY.md 的第 1 个 "## " 之前，插入「开工流程」块（强制先读索引）。"""
from pathlib import Path

M = Path('/Users/yurentao/Documents/分析/kaggle/QC/MEMORY.md')
txt = M.read_text(encoding='utf-8')

BLOCK = '''## 🔒🔒🔒 开工流程（每次新会话 / 新任务，必须按顺序做，不许跳过）

**1. 先读 `docs/INDEX.md`**（135 篇文档的一句话索引，24KB，1 分钟）
   → 找「这次任务的主题」落在哪几篇，不要凭记忆
**2. 只读那 3-5 篇的「结论先行」段落**（不是全文）
**3. 对照 MEMORY 里的「42 号文档已定 8 条边界」和「已否证清单」**
   → 已定的结论不许重新发现
**4. 才开始动手**

**新文档写完后**：跑 `python3 experiments/build_index.py` 更新索引（一条命令）。

**⚠️ 反面案例（2026-11-05）**：我跳过 1-3 步，直接「重新发现」了 `docs/42`（11-01）已经查完的 chem toolkit 结论，
白花 1 小时，还在 docs/133 里写了「第一次完整闭环」这种错话（见 docs/134 的审查报告）。

**⚠️ 检索方式**：用「主题词」（chem / invsqrt / dqi / 边界 / 路线）搜，不要只用「技术词」（某个函数名）。
`docs/42` 的标题是「两条高可信路线的真实状态」—— 用 `dfthc_math` 搜不到，用「chem 路线」才搜得到。

---

'''

# 找第一个 "## " 的位置（跳过文件标题和引用块）
idx = None
for marker in ['## 🔒🔒🔒 绝对边界', '## 🔒']:
    i = txt.find(marker)
    if i >= 0:
        idx = i
        break
if idx is None:
    raise SystemExit('没找到插入点')

new = txt[:idx] + BLOCK + txt[idx:]
M.write_text(new, encoding='utf-8')
print(f'✓ 已插入开工流程（原 {len(txt)} 字符 → {len(new)}）')
print()
print('=== 插入后顶部 40 行 ===')
for i, l in enumerate(new.split('\n')[:40], 1):
    print(f'{i:>2}| {l}')
