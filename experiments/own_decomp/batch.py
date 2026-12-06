"""批量试相位对替换，记录失败数。"""
import sys, subprocess
cands=[int(x) for x in open('/tmp/cands.txt').read().split()]
print('候选', len(cands))
best=[]
for i in cands:
    out=f'/tmp/b_{i}.kmb'
    r=subprocess.run([sys.executable,'experiments/own_decomp/replace_pair.py',str(i),out],capture_output=True,text=True)
    if r.returncode!=0:
        print(f'  {i}: 构建失败'); continue
    q=subprocess.run([sys.executable,'experiments/own_decomp/judge.py',out],capture_output=True,text=True)
    line=q.stdout.split('\n')[0]
    n=int(line.split('失败 ')[1].split(' /')[0]) if '失败 ' in line else -1
    print(f'  {i}: {line}', flush=True)
    best.append((n,i))
best.sort()
print('\n最好的五个:', best[:5])
