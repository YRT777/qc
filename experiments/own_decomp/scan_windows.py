"""扫描 36Q 电路：找「HMR 之后、由该经典位条件控制、只花 Toffoli 修相位」的窗口。"""
import sys, re, collections
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km
c=km.Circuit.from_file('/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb', format='kmb')
s=str(c); s0=s.find("'''"); body=s[s0+3:s.rfind("'''")]
ops=[l.strip() for l in body.split('\n') if l.strip()]
print('总 op 数', len(ops))

# 每个 HMR 写出的经典位
hmr_bit={}
for i,l in enumerate(ops):
    p=l.split()
    if p[0]=='HMR' and len(p)>=3: hmr_bit[p[2]]=i
print('HMR 数', len(hmr_bit))

# 统计每个经典位在后续被条件使用的次数与涉及的门型
use=collections.defaultdict(lambda: collections.Counter())
for l in ops:
    if ' if ' not in l: continue
    p=l.split(); bit=p[-1]; op=p[0]
    if bit in hmr_bit: use[bit][op]+=1

costly={'CCX','CCZ','AND','Z_POW','CSWAP'}
rows=[]
for bit,ctr in use.items():
    tot=sum(ctr.values()); bad=sum(v for k,v in ctr.items() if k in costly)
    rows.append((bad, tot, bit, dict(ctr)))
rows.sort(reverse=True)
print(f'\n被条件引用的 HMR 位 {len(rows)} 个；按「含昂贵门」排序，前 12：')
for bad,tot,bit,ctr in rows[:12]:
    print(f'  {bit:8s} 昂贵门 {bad:5d} / 总引用 {tot:5d}  {ctr}')
