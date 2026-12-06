"""找「目标位后续只用于相位」的 CCX。"""
import sys
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
import kickmix as km
import invsqrt_lib as L
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/po.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/po.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
PHASE={'Z','CZ','CCZ','Z_POW','NEG','T','S'}
res=[]
for i,o in enumerate(ops):
    if o[0]!='CCX': continue
    a,b,t=o[1]; cond=o[3]
    # 往后看：t 下一次出现是被改写（当目标），还是只作相位
    kind=None
    for j in range(i+1, len(ops)):
        p=ops[j]; ws=p[1] or ()
        if t not in ws: continue
        if p[0] in PHASE: kind='phase'; break
        if p[0] in ('CX','CCX','CSWAP','SWAP'):
            # 目标是最后一个线
            if ws[-1]==t: kind='write'; break
            kind='control'; break
        kind=p[0]; break
    if kind=='phase': res.append((i,a,b,t,cond))
print(f'CCX 总数 {sum(1 for o in ops if o[0]=="CCX")}；目标位只作相位的 {len(res)}')
for r in res: print('  op', r[0], 'CCX', r[1], r[2], '→', r[3], 'cond', r[4])
