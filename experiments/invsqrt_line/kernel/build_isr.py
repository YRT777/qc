"""在 Kaggle(Linux) 上重建 v155 isr 的 invsqrt，输出 kmb 与哈希。"""
import hashlib, subprocess, sys, tarfile, shutil
from pathlib import Path
WORK=Path('/kaggle/working')
SRC=next(Path('/kaggle/input').rglob('isr_source_targz.bin'), None)
print('输入:', SRC, flush=True)
arc=WORK/'src'; arc.mkdir(exist_ok=True)
d=arc/'isr_source'
if d.exists(): shutil.rmtree(d)
with tarfile.open(SRC) as t: t.extractall(arc)
print('文件数', sum(1 for _ in d.rglob('*')), flush=True)
OUT=WORK/'out'; OUT.mkdir(exist_ok=True)
r=subprocess.run([sys.executable,'-B','build.py',str(OUT)], cwd=str(d), capture_output=True, text=True, timeout=6000)
print('--- out ---'); print(r.stdout[-2500:])
print('--- err ---'); print(r.stderr[-2500:])
print('returncode', r.returncode)
k=OUT/'invsqrt.kmb'
if k.exists():
    h=hashlib.sha256(k.read_bytes()).hexdigest()
    print('大小', k.stat().st_size, 'sha256', h)
    print('期望 b4ba2126a1ac435af2ab4e8e8394eb79bdf9dfae1ccb2aad06e5fad177e47608')
    print('匹配', h=='b4ba2126a1ac435af2ab4e8e8394eb79bdf9dfae1ccb2aad06e5fad177e47608')
else:
    print('无产出')
