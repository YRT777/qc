"""chem 的 T 剖析：每个 angle_k 电路的 T 和操作构成。"""
import sys, io, collections, glob, os
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

D = sys.argv[1] if len(sys.argv)>1 else '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v14/dfthcsos'
files = sorted(glob.glob(os.path.join(D,'angle_k_*.kmb')))
print(f'{"文件":<18} {"Q":>4} {"总操作":>10} {"CCX":>7} {"CCZ":>5} {"CSWAP":>6} {"T":>7} {"CX":>9}')
print('-'*78)
tot_T = 0; tot_q = 0
rows = []
for f in files:
    c = km.Circuit.from_file(open(f,'rb'), format='kmb')
    Q = c.num_qubits
    buf = io.StringIO(); c.to_file(buf, format='kmx')
    ops = collections.Counter()
    for line in buf.getvalue().split('\n'):
        if line and not line.startswith(('REGISTER','APPEND')):
            ops[line.split(' ',1)[0]] += 1
    del buf
    T = ops['CCX'] + ops['CCZ'] + ops['CSWAP']
    tot_T += T; tot_q += Q
    rows.append((os.path.basename(f), Q, sum(ops.values()), ops['CCX'], ops['CCZ'], ops['CSWAP'], T, ops['CX'], dict(ops)))
    print(f'{os.path.basename(f):<18} {Q:>4} {sum(ops.values()):>10,} {ops["CCX"]:>7,} {ops["CCZ"]:>5} {ops["CSWAP"]:>6} {T:>7,} {ops["CX"]:>9,}')
print('-'*78)
print(f'合计 T = {tot_T:,}（验证器报 15,321；差 {abs(tot_T-15321)}）')
print(f'平均 Q = {tot_q/len(files):.0f}')
print()
# 平均每个电路的操作构成
agg = collections.Counter()
for r in rows:
    for k,v in r[8].items(): agg[k] += v
print('15 个电路的操作类型合计:')
for k,v in agg.most_common():
    print(f'  {k:<16} {v:>10,}')
