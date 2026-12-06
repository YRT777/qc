"""自动跟版：查新 notebook → 下载 → 读 cost → 组装候选包 → 本地验证 → 报告。

⚠️ 不自动提交（提交不可逆），只准备好 submission.zip 并报告差异。
"""
import subprocess, json, os, re, sys, zipfile, datetime
from pathlib import Path

QC = Path('/Users/yurentao/Documents/分析/kaggle/QC')
COMP = 'google-verifiable-quantum-circuit-compilation'
STATE = QC / 'logs' / 'track_state.json'
WORK = QC / 'data' / 'raw' / 'public_parts' / 'track'
CAND = QC / 'submissions' / 'candidate'
LOG = QC / 'logs' / 'auto_track.log'
PY = os.environ.get('PY', 'python3')

# 当前最好（v17 提交的，LB 24.94081 / 2026-11-06 08:38 北京）
# 历史：v14 24.69657 (97921.58 / 375335e6 / 307606537.91) → v15 24.78574 → v16 24.84309 → v17 24.94081
# ⚠️ 2026-11-07 纠错：chem 原写 300353906（错，来自 docs/172 的误转写），
#    用官方 verifier 本地实测 v17 的 dfthcsos = 299,673,103.43；
#    且 299,673,103 反算 gm = 24.94082 ≈ 实际 LB 24.94081，而 300,353,906 反算 gm = 24.92196（对不上）。
BEST = {'invsqrt': 97747.22, 'dqi': 374771517852.0, 'chem': 299673103.43, 'gm': 24.94081}

def log(m):
    ts = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    line = f'[{ts}] {m}'
    print(line, flush=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    open(LOG, 'a').write(line + '\n')

def sh(cmd, timeout=600):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, shell=isinstance(cmd,str))

def load_state():
    if STATE.exists():
        return json.load(open(STATE))
    return {'seen': [], 'best': BEST}

def save_state(s):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    json.dump(s, open(STATE,'w'), indent=2)

def list_kernels(n=25):
    r = sh(['kaggle','kernels','list','--competition',COMP,'--sort-by','dateRun','--page-size',str(n)])
    rows = []
    for line in r.stdout.split('\n')[2:]:
        parts = line.split()
        if len(parts) >= 3 and '/' in parts[0]:
            title = ' '.join(parts[1:-1])
            rows.append({'ref': parts[0], 'title': title, 'time': parts[-3] if len(parts)>3 else ''})
    return rows

def pull_output(ref, dest):
    dest.mkdir(parents=True, exist_ok=True)
    r = sh(['kaggle','kernels','output',ref,'-p',str(dest)], timeout=180)
    return (dest/'submission.zip').exists()

def read_costs(dest):
    """从 log / summary.json 读三项 cost。"""
    # 优先 summary.json
    sj = dest/'summary.json'
    if sj.exists():
        try:
            d = json.load(open(sj))
            v = d.get('verifiers', {})
            out = {}
            for k in ('invsqrt','dqi','dfthcsos'):
                if k in v: out[k] = v[k].get('score')
            if 'gm' in d: out['gm'] = d['gm']
            elif d.get('geometric_mean'): out['gm'] = d['geometric_mean']
            if out: return out
        except Exception: pass
    # 退回 log 正则
    out = {}
    for lg in dest.glob('*.log'):
        try:
            txt = lg.read_text(errors='replace')
        except Exception: continue
        for k, pat in (('invsqrt', r'invsqrt: cost ([\d.]+)'), ('dqi', r'dqi: cost ([\d.]+)'),
                       ('dfthcsos', r'dfthcsos: cost ([\d.]+)'), ('gm', r'composite score: ([\d.]+)')):
            m = re.search(pat, txt)
            if m: out[k] = float(m.group(1))
        # 格式二（2026-11-06 补）：verifier 打印表
        #   invsqrt | Ref: 2,076,774.23 | Cost: 97,747.22 | Ratio: 21.2464
        # [^"] 防跨 JSON 记录误匹配；数字带千分位逗号
        for k in ('invsqrt', 'dqi', 'dfthcsos'):
            if k in out: continue
            m = re.search(rf'{k}\s*\|\s*Ref:[^"]*?\|\s*Cost:\s*([\d,]+\.?\d*)', txt)
            if m: out[k] = float(m.group(1).replace(',', ''))
        # 格式六（2026-11-08 补）：冒号 + Ref=/Cost=/Ratio=，无竖线
        #   invsqrt   : Ref=2,076,774.23  Cost=95,492.92  Ratio=21.74794×
        # 2026-11-08 踩坑：ozertuu/25-136 就是这种格式，旧规则只抓到 gm=25.14，
        # 漏掉 invsqrt 95,492.92（比基准好 2.31%，而脚本却报了另一份较差的 96,019.94）。
        for k in ('invsqrt', 'dqi', 'dfthcsos'):
            if k in out: continue
            m = re.search(rf'(?<![A-Za-z0-9_]){k}\s*:\s*Ref=[^"]*?Cost=\s*([\d,]+\.?\d*)', txt)
            if m: out[k] = float(m.group(1).replace(',', ''))
        if 'gm' not in out:
            m = re.search(r'GEOMETRIC MEAN:\s*([\d.]+)', txt)
            if m: out['gm'] = float(m.group(1))
        # 格式三（2026-11-06 补）：per-task 汇总行
        #   invsqrt: syed3000 Own-Circuit 24.84 PASS 97747.21542645775 (0 s)
        # 注意排除 `invsqrt v6: PASS, cost 165026...`（那是验证候选，不是最终包）：
        # 键名后必须紧跟冒号，`invsqrt v6:` 不匹配。
        for k in ('invsqrt', 'dqi', 'dfthcsos'):
            if k in out: continue
            m = re.search(rf'(?<![A-Za-z0-9_]){k}:\s[^"]*?PASS\s+([\d.]+)\s*\(', txt)
            if m: out[k] = float(m.group(1))
        # 格式四（2026-11-06 补）：milosg 风格，科学计数法
        #   invsqrt   PASS  Q=  62  cost=97875.1  ratio=21.2186x  (780s)
        #   dqi       PASS  Q= 891  cost=3.7532e+11  ratio=65.1163x
        for k in ('invsqrt', 'dqi', 'dfthcsos'):
            if k in out: continue
            m = re.search(rf'(?<![A-Za-z0-9_]){k}\s+PASS\s+Q=\s*\d+\s+cost=([\d.eE+\-]+)', txt)
            if m: out[k] = float(m.group(1))
        # 格式五（2026-11-06 补）：无冒号，结尾汇总行（取最后一条）
        #   invsqrt   cost 97921.579543  ratio 21.20855
        for k in ('invsqrt', 'dqi', 'dfthcsos'):
            if k in out: continue
            ms = re.findall(rf'(?<![A-Za-z0-9_]){k}\s+cost\s+([\d.eE+\-]+)', txt)
            if ms:
                try: out[k] = float(ms[-1])
                except ValueError: pass
        if 'gm' not in out:
            m = re.search(r'(?:GEOMETRIC MEAN|GM)[:\s]+([\d.]+)', txt)
            if m: out['gm'] = float(m.group(1))
    return out

def main():
    log('='*60); log('自动跟版启动')
    st = load_state()
    # 基准以模块常量 BEST 为准（手工维护）；否则旧 state 里的历史 best 会一直覆盖新基准
    st['best'] = dict(BEST)
    seen = set(st.get('seen', []))
    kernels = list_kernels()
    log(f'扫到 {len(kernels)} 个 kernel')

    # 只要标题带分数的（24.x / 25.x / 26.x），这些才可能有 submission.zip
    # ref 里的分数形如 24-69 / 25-3（横线分隔）
    scored = [k for k in kernels if re.search(r'2[3-9]-\d{1,2}', k['ref'])]
    log(f'标题带分数的: {len(scored)} 个')
    new = [k for k in scored if k['ref'] not in seen]
    log(f'未处理过的: {len(new)} 个')

    found = []
    for k in new[:3]:
        ref = k['ref']
        dest = WORK / ref.replace('/','__')
        log(f'下载 {ref} ...')
        if not pull_output(ref, dest):
            log(f'  无 submission.zip，跳过'); seen.add(ref); save_state({'seen': sorted(seen), 'best': st['best']}); continue
        costs = read_costs(dest)
        if costs:
            gm = costs.get('gm')
            log(f'  cost: { {kk:round(v,2) if isinstance(v,float) else v for kk,v in costs.items()} }')
            found.append({'ref': ref, 'dest': str(dest), 'costs': costs})
        seen.add(ref); save_state({'seen': sorted(seen), 'best': st['best']})

    # 找「哪一项比 BEST 好」——门槛 0.1%（余总定：低于基准 0.1% 以上才算更优）
    THRESH = 0.999
    better = []
    for f in found:
        c = f['costs']
        for task, key in (('invsqrt','invsqrt'), ('dqi','dqi'), ('chem','dfthcsos')):
            v = c.get(key)
            if v and v < st['best'].get(task, 1e30) * THRESH:
                better.append((task, f['ref'], v, st['best'].get(task)))
    log('')
    if better:
        log('★ 发现更优零件：')
        for t, ref, v, old in better:
            log(f'  {t}: {v:,.2f}（当前 {old:,.2f}，好 {(1-v/old)*100:.2f}%）  来自 {ref}')
    else:
        log('没有比当前更好的零件')

    st['seen'] = sorted(seen)
    save_state(st)
    log('完成')
    return found, better

if __name__ == '__main__':
    try:
        found, better = main()
    except Exception as e:
        log(f'异常: {type(e).__name__}: {e}')
        raise
