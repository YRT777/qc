"""对指定 op 下标做全量验证（3,133,452 个输入），输出 PASS 与 cost。"""
import sys, subprocess, json, tempfile, os
KMX='/tmp/iv36.kmx'; VER='data/raw/verifiers/invsqrt/verify_submission_invsqrt.py'
PYTHON=os.path.expanduser('~/miniforge3/bin/python')
all_lines=open(KMX).read().splitlines()
regs=[l for l in all_lines if l.startswith(('APPEND_TO_REGISTER','REGISTER'))]
ops=[l for l in all_lines if not l.startswith(('APPEND_TO_REGISTER','REGISTER'))]

def full(cand):
    txt='\n'.join(regs+cand)+'\n'
    with tempfile.NamedTemporaryFile('w',suffix='.kmx',delete=False) as f:
        f.write(txt); p=f.name
    try:
        r=subprocess.run([PYTHON,VER,p],capture_output=True,text=True,timeout=1800)
        o=r.stdout; i=o.find('{')
        if i<0: return None
        return json.loads(o[i:o.rfind('}')+1])
    finally:
        os.unlink(p)

for idx in [int(x) for x in sys.argv[1:]]:
    cand=ops[:idx]+ops[idx+1:]
    d=full(cand)
    if not d: print(f'op {idx}: 解析失败', flush=True); continue
    w=d.get('worst_error_over_tolerance')
    wtxt=f'{w:.4f}' if isinstance(w,float) else str(w)
    print(f"op {idx} ({ops[idx][:34]}): {d.get('status')}  score={d.get('score')}  "
          f"worst={wtxt}  T={d.get('toffoli_count')}  err={str(d.get('error'))[:60]}", flush=True)
