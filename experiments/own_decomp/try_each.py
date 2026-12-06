"""逐个块试删，每个用两个 salt 判。"""
import sys
sys.path.insert(0,'experiments/own_decomp')
import subprocess
bits=[1408,606,650,694,738,782,826,870,914,958]
for b in bits:
    out=f'/tmp/one_{b}.kmb'
    r=subprocess.run([sys.executable,'experiments/own_decomp/apply_cut.py',str(b),out],capture_output=True,text=True)
    print(r.stdout.strip())
    ok=True
    for salt in ('','private-1'):
        q=subprocess.run([sys.executable,'experiments/own_decomp/judge.py',out,salt],capture_output=True,text=True)
        line=q.stdout.strip().split('\n')[0]
        print('   ', line)
        if '失败 0 ' not in line: ok=False
    print(f'   ⇒ {b}: {"可删" if ok else "不可删"}')
