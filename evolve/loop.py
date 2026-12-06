"""进化循环：LLM 提基因（python 代码）→ 评估器打分 → 留最好的。

用法：python evolve/loop.py [代数]
"""
import os, sys, json, re, shutil, subprocess, importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import evaluator as E
import prompt as PR

ENV = Path('/Users/yurentao/Documents/分析/us_stock_sentiment/.env')
def api_key():
    for ln in ENV.read_text(encoding='utf-8').splitlines():
        if ln.startswith('DEEPSEEK_API_KEY'):
            return ln.split('=', 1)[1].strip().strip('"').strip("'")
    raise SystemExit('没找到 key')

def ask(prompt, model='deepseek-chat'):
    import requests
    r = requests.post('https://api.deepseek.com/chat/completions',
        headers={'Authorization': f'Bearer {api_key()}', 'Content-Type': 'application/json'},
        json={'model': model, 'messages': [{'role': 'user', 'content': prompt}],
              'temperature': 0.9, 'max_tokens': 6000}, timeout=180)
    r.raise_for_status()
    return r.json()['choices'][0]['message']['content']

def extract_code(txt):
    m = re.search(r'```(?:python)?\s*(.*?)```', txt, re.S)
    body = m.group(1) if m else txt
    lines = [l for l in body.splitlines() if not l.strip().startswith('```')]
    return '\n'.join(lines).strip()

def main(gens=int(sys.argv[1]) if len(sys.argv) > 1 else 3):
    best = ROOT / 'genome_seed.py'
    cost, err, dirty, info = E.evaluate(str(best), nq=12)
    archive = [{'gen': 0, 'cost': cost, 'err': err, 'file': str(best)}]
    print(f'gen 0  cost={cost:.1f}  err={err:.2e}  脏{dirty}  {info}')
    why = ''
    for g in range(1, gens + 1):
        code = Path(best).read_text()
        p = PR.build(code, g, cost, err, why)
        try:
            out = ask(p)
        except Exception as e:
            print('模型调用失败', str(e)[:80]); break
        cand = ROOT / f'cand_g{g}.py'
        cand.write_text(extract_code(out))
        try:
            c2, e2, d2, i2 = E.evaluate(str(cand), nq=12)
        except Exception as e:
            why = f'运行出错: {type(e).__name__}: {str(e)[:80]}'
            print(f'gen {g}  编译/仿真失败: {why}'); continue
        ok = (e2 < 1e-6 and d2 == 0)
        print(f'gen {g}  cost={c2:.1f}  err={e2:.2e}  脏{d2}  {"通过" if ok else "不合格"}  {i2}')
        archive.append({'gen': g, 'cost': c2, 'err': e2, 'dirty': d2, 'file': str(cand), 'ok': bool(ok)})
        if ok and c2 < cost:
            best = cand; cost, err = c2, e2; why = ''
            print(f'  → 留用，新基线 {cost:.1f}')
        else:
            why = f'cost {c2:.1f} 不优于 {cost:.1f}' if c2 >= cost else '相位误差超容差'
    (ROOT / 'archive.json').write_text(json.dumps(archive, indent=1))
    print(f'\n最好: {best}  cost={cost:.1f}  err={err:.2e}')

if __name__ == '__main__':
    main()
