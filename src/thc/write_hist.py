"""统计「每个量子比特的写次数分布」，找「写次数少」的可回收 ancilla。"""
import sys, io, collections
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

path = sys.argv[1]
c = km.Circuit.from_file(open(path,'rb'), format='kmb')
Q = c.num_qubits
buf = io.StringIO(); c.to_file(buf, format='kmx')
writes = collections.Counter()
for line in buf.getvalue().split('\n'):
    if not line or line.startswith(('REGISTER','APPEND')): continue
    p = line.split(); op = p[0]; args = p[1:]
    q = [a for a in args if a.startswith('q')]
    if op == 'CCX':
        if len(q)>=3: writes[q[2]] += 1
    elif op in ('CX','SWAP','CSWAP'):
        if len(q)>=2:
            writes[q[1]] += 1
            if len(q)>=3: writes[q[2]] += 1
    elif op in ('X','Z','R','HMR'):
        if q: writes[q[0]] += 1
del buf
# 分布
hist = collections.Counter()
for i in range(Q):
    hist[min(writes.get(f'q{i}',0), 20)] += 1
print(f'Q = {Q}')
print('写次数分布（>=20 归到 20）:')
for k in sorted(hist):
    bar = '#' * min(60, hist[k]//2)
    print(f'  {k:>3} 次: {hist[k]:>4} 个比特  {bar}')
print()
for thr in (1,2,3,5,10):
    n = sum(v for k,v in hist.items() if k<=thr)
    print(f'写次数 <= {thr} 的比特数: {n}')
