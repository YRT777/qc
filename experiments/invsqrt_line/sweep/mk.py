import json, os, sys
VARIANTS = {
 'v1_rowopt_wide': {'rowopt_comp': 6, 'rowopt_pw': 12},
 'v2_rowopt_wider': {'rowopt_comp': 8, 'rowopt_pw': 16},
 'v3_bt8_br9': {'bt': 8, 'br': 9},
 'v4_w25ret0': {'w25ret': 0},
}
TPL = '''"""扫 cfg 旋钮：{name}。cap 保持 39，目标压低 C。"""
import hashlib, json, os, subprocess, sys, tarfile, shutil
from pathlib import Path
PATCH = {patch}
WORK = Path('/kaggle/working')
SRC = next(Path('/kaggle/input').rglob('isr_source_targz.bin'), None)
arc = WORK/'src'; arc.mkdir(exist_ok=True)
d = arc/'isr_source'
if d.exists(): shutil.rmtree(d)
with tarfile.open(SRC) as t: t.extractall(arc)
cfg = d/'repo/experiments/isr/iterations/758_isr_leader_public/public_generator/invsqrt/cfg/cfg_M.json'
j = json.loads(cfg.read_text()); before = {{k: j.get(k) for k in PATCH}}
j.update(PATCH); cfg.write_text(json.dumps(j, indent=1))
print('patch', before, '->', PATCH, flush=True)
pk = d/'repo/experiments/isr/iterations/772_isr_769_dial_w8/package/build/build_only.py'
s = pk.read_text()
s = s.replace('assert circuit.num_qubits == 39', 'print("num_qubits", circuit.num_qubits, flush=True)')
s = s.replace('    raise SystemExit(f"built {{digest}}, expected {{OUT_SHA256}}")', '    print("OUTPUT DIFFERS", digest, flush=True)')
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
'''
for name, patch in VARIANTS.items():
    d = name; os.makedirs(d, exist_ok=True)
    open(f'{d}/build_sweep.py','w').write(TPL.format(name=name, patch=json.dumps(patch)))
    meta = {"id": f"rogersjohnson/qcc-isr-{name.replace('_','-')}", "title": f"qcc isr {name}",
            "code_file": "build_sweep.py", "language": "python", "kernel_type": "script",
            "is_private": True, "enable_gpu": False, "enable_internet": False,
            "dataset_sources": ["dziyanavalenta/q2026-v155-isr-generator"],
            "competition_sources": [], "kernel_sources": []}
    json.dump(meta, open(f'{d}/kernel-metadata.json','w'), indent=1)
print('生成', len(VARIANTS), '个变体')
