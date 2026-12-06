"""改 cap 重建 invsqrt，看能否用更少比特。CAP 由环境变量给，默认 38。"""
import hashlib, json, os, subprocess, sys, tarfile, shutil
from pathlib import Path
CAP = int(os.environ.get('CAP', '38'))
WORK = Path('/kaggle/working')
SRC = next(Path('/kaggle/input').rglob('isr_source_targz.bin'), None)
arc = WORK/'src'; arc.mkdir(exist_ok=True)
d = arc/'isr_source'
if d.exists(): shutil.rmtree(d)
with tarfile.open(SRC) as t: t.extractall(arc)

# 1) 改 cap
cfg = d/'repo/experiments/isr/iterations/758_isr_leader_public/public_generator/invsqrt/cfg/cfg_M.json'
j = json.loads(cfg.read_text()); old = j.get('cap'); j['cap'] = CAP
cfg.write_text(json.dumps(j, indent=1))
print(f'cap {old} -> {j["cap"]}', flush=True)

# 2) 放宽写死的断言（比特数与两个哈希）
pk = d/'repo/experiments/isr/iterations/772_isr_769_dial_w8/package/build/build_only.py'
s = pk.read_text()
s = s.replace('assert circuit.num_qubits == 39', f'print("num_qubits", circuit.num_qubits, flush=True)')
s = s.replace('assert hashlib.sha256(base.read_bytes()).hexdigest() == BASE_SHA256', 'print("base sha", hashlib.sha256(base.read_bytes()).hexdigest()[:16], flush=True)')
s = s.replace('    raise SystemExit(f"built {digest}, expected {OUT_SHA256}")', '    print("OUTPUT DIFFERS from pinned", digest, flush=True)')
pk.write_text(s)

OUT = WORK/'out'; OUT.mkdir(exist_ok=True)
r = subprocess.run([sys.executable,'-B','build.py',str(OUT)], cwd=str(d), capture_output=True, text=True, timeout=6000)
print('--- out ---'); print(r.stdout[-2000:])
print('--- err ---'); print(r.stderr[-2500:])
print('returncode', r.returncode)
k = OUT/'invsqrt.kmb'
if k.exists():
    print('大小', k.stat().st_size, 'sha256', hashlib.sha256(k.read_bytes()).hexdigest(), flush=True)
    sys.path.insert(0,'/kaggle/input')
    try:
        import kickmix as km
        c = km.Circuit.from_file(str(k), format='kmb')
        print('Q =', c.num_qubits, '| CCX =', dict(c.operation_statistics()).get('CCX'), flush=True)
    except Exception as e:
        print('kickmix 读不了:', e)
else:
    print('无产出')
    print('=== 诊断：内层日志 ===', flush=True)
    for name in ('stack.log','build.log'):
        for f in list(WORK.rglob(name))[:2]:
            print('---', f, flush=True)
            try:
                print(''.join(f.read_text(errors='replace').splitlines(True)[-45:]), flush=True)
            except Exception as e: print(e)
    for f in list(WORK.rglob('*.log'))[:6]:
        print('LOG?', f, f.stat().st_size)
