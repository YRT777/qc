"""扫 cfg 旋钮：v1_rowopt_wide。cap 保持 39，目标压低 C。"""
import hashlib, json, os, subprocess, sys, tarfile, shutil
from pathlib import Path
PATCH = {"fc2": ["norm", "w26", "h1c", "h1b"]}
WORK = Path('/kaggle/working')
SRC = next(Path('/kaggle/input').rglob('isr_source_targz.bin'), None)
arc = WORK/'src'; arc.mkdir(exist_ok=True)
d = arc/'isr_source'
if d.exists(): shutil.rmtree(d)
with tarfile.open(SRC) as t: t.extractall(arc)
cfg = d/'repo/experiments/isr/iterations/758_isr_leader_public/public_generator/invsqrt/cfg/cfg_M.json'
j = json.loads(cfg.read_text()); before = {k: j.get(k) for k in PATCH}
j.update(PATCH); cfg.write_text(json.dumps(j, indent=1))
print('patch', before, '->', PATCH, flush=True)
pk = d/'repo/experiments/isr/iterations/772_isr_769_dial_w8/package/build/build_only.py'
s = pk.read_text()
s = s.replace('assert circuit.num_qubits == 39', 'print("num_qubits", circuit.num_qubits, flush=True)')
s = s.replace('    raise SystemExit(f"built {digest}, expected {OUT_SHA256}")', '    print("OUTPUT DIFFERS", digest, flush=True)')
pk.write_text(s)
OUT = WORK/'out'; OUT.mkdir(exist_ok=True)
r = subprocess.run([sys.executable,'-B','build.py',str(OUT)], cwd=str(d), capture_output=True, text=True, timeout=6000)
print('rc', r.returncode, flush=True)
k = OUT/'invsqrt.kmb'
if k.exists():
    h = hashlib.sha256(k.read_bytes()).hexdigest()
    print('hash', h, 'size', k.stat().st_size, flush=True)
    sys.path.insert(0, str(d/'repo/host_provided/kickmix'))
    try:
        import kickmix as km
        c = km.Circuit.from_file(str(k), format='kmb')
        st = dict(c.operation_statistics())
        print('Q', c.num_qubits, '| CCX', st.get('CCX'), '| CSWAP', st.get('CSWAP'), '| HMR', st.get('HMR'), '| CX', st.get('CX'), '| CZ', st.get('CZ'), flush=True)
    except Exception as e: print('stats fail', e)
else:
    print('无产出')
    for f in list(WORK.rglob('stack.log'))[:2]:
        print('---', f); print(''.join(f.read_text(errors='replace').splitlines(True)[-30:]), flush=True)
