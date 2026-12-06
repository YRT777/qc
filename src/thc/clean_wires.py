"""干净线扫描：找「只被读、从不被写」的量子比特（可 HMR 清空 → 降 Q）。

判定：
  写 = 出现在 CCX 的第 3 参数、CX/SWAP 的任一参数、X/Z/R 的目标
  读 = 出现在 CCX 的前 2 参数、CX/SWAP 的控制
  「干净」= 写次数 <= 1（只被初始化写一次）
"""
import sys, io, collections, json
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

def scan(path):
    c = km.Circuit.from_file(open(path, 'rb'), format='kmb')
    total_q = c.num_qubits
    buf = io.StringIO(); c.to_file(buf, format='kmx')
    txt = buf.getvalue()
    reads = collections.Counter()
    writes = collections.Counter()
    n_ops = 0
    for line in txt.split('\n'):
        if not line or line.startswith(('REGISTER','APPEND')):
            continue
        parts = line.split()
        op = parts[0]
        args = parts[1:]
        n_ops += 1
        if op == 'CCX':
            q = [a for a in args if a.startswith('q')]
            if len(q) >= 3:
                reads[q[0]] += 1; reads[q[1]] += 1; writes[q[2]] += 1
        elif op in ('CX','SWAP','CSWAP'):
            q = [a for a in args if a.startswith('q')]
            if len(q) >= 2:
                reads[q[0]] += 1
                writes[q[1]] += 1
                if len(q) >= 3: writes[q[2]] += 1
        elif op in ('X','Z','R','HMR'):
            q = [a for a in args if a.startswith('q')]
            if q: writes[q[0]] += 1
        elif op in ('CZ','CCZ'):
            q = [a for a in args if a.startswith('q')]
            for x in q: reads[x] += 1
    del txt
    all_bits = [i for i in range(total_q)]
    clean = [i for i in all_bits if writes.get(f'q{i}',0) <= 1 and reads.get(f'q{i}',0) >= 0 and writes.get(f'q{i}',0) == 0]
    never_used = [i for i in all_bits if reads.get(f'q{i}',0)==0 and writes.get(f'q{i}',0)==0]
    return dict(num_qubits=total_q, num_ops=n_ops,
                clean_cnt=len(clean), clean_max=max(clean) if clean else -1,
                never_used=len(never_used),
                top_writes=writes.most_common(3),
                bottom_writes=writes.most_common()[-5:] if writes else [])

if __name__ == '__main__':
    p = sys.argv[1] if len(sys.argv)>1 else '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v11_final/dqi.kmb'
    r = scan(p)
    print(json.dumps(r, indent=2, ensure_ascii=False))
