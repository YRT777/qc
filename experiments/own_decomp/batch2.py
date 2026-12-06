"""对全部 64 个候选重试（窗口放宽），记录失败数。"""
import sys, subprocess
cands=[int(x) for x in open('/tmp/cands.txt').read().split()]
res=[]
for i in cands:
    out=f'/tmp/c2_{i}.kmb'
    r=subprocess.run([sys.executable,'experiments/own_decomp/replace_pair.py',str(i),out],capture_output=True,text=True)
    if r.returncode!=0:
        res.append((-2,i)); continue
    q=subprocess.run([sys.executable,'experiments/own_decomp/judge.py',out],capture_output=True,text=True)
    line=q.stdout.split('\n')[0]
    n=int(line.split('失败 ')[1].split(' /')[0]) if '失败 ' in line else -1
    res.append((n,i)); print(f'  {i}: 失败 {n}', flush=True)
res.sort()
print('\n最好的六个:', res[:6])
