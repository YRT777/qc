"""在 Kaggle(Linux) 上重建 v156 dqi，输出 dqi.kmb 及其哈希。"""
import hashlib, os, subprocess, sys, tarfile, shutil
from pathlib import Path

WORK = Path('/kaggle/working')
SRC = None
for p in Path('/kaggle/input').rglob('dqi_source_targz.bin'):
    SRC = p; break
print('输入包:', SRC, flush=True)

OUT = WORK / 'build'; OUT.mkdir(exist_ok=True)
arc = WORK / 'src'; arc.mkdir(exist_ok=True)
d = arc / 'dqi_source'
if d.exists(): shutil.rmtree(d)
with tarfile.open(SRC) as t: t.extractall(arc)
print('解出文件数:', sum(1 for _ in d.rglob('*')), flush=True)

r = subprocess.run([sys.executable, '-B', 'build.py', str(OUT)], cwd=str(d),
                   capture_output=True, text=True, timeout=7000)
print('--- stdout ---'); print(r.stdout[-3000:])
print('--- stderr ---'); print(r.stderr[-3000:])
print('returncode', r.returncode)

kmb = OUT / 'dqi.kmb'
if kmb.exists():
    h = hashlib.sha256(kmb.read_bytes()).hexdigest()
    print('dqi.kmb 大小', kmb.stat().st_size, 'sha256', h)
    print('期望 1abd01dedaeaad13194426261b221691268e7b88b53c5817eaf8e8d45c5e2912')
    print('匹配:', h == '1abd01dedaeaad13194426261b221691268e7b88b53c5817eaf8e8d45c5e2912')
else:
    print('没有产出 dqi.kmb')
