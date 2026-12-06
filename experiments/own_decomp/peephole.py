"""扫相邻的完全逆对：同门、同线、同条件，中间不碰相关线 ⇒ 可抵消。"""
import sys, collections
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
import kickmix as km
import invsqrt_lib as L

SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/pe.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/pe.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
print('op 数', len(ops))
print('样例:', ops[100], ops[101])

def key(o):
    # 自逆门：同名可逆。Z_POW 需要角度取反
    nm,w,bit,cond,ang = o
    return (nm, tuple(w) if w else (), cond, ang)

SELF={ 'CX','CCX','CZ','CCZ','X','Z','CSWAP','HMR','NEG','BIT_INVERT' }
cand=[]
for i,o in enumerate(ops):
    nm,w,bit,cond,ang=o
    if nm not in SELF: continue
    ws=set(w) if w else set()
    for j in range(i+1, min(i+9, len(ops))):
        p=ops[j]; nm2,w2,bit2,cond2,ang2=p
        if nm2!=nm or tuple(w2)!=tuple(w) or cond2!=cond: continue
        # 中间不能碰相关线
        if any((set(ops[k][1] or ()) & ws) for k in range(i+1,j)): continue
        cand.append((i,j,nm)); break
print(f'\n候选逆对: {len(cand)}')
cnt=collections.Counter(x[2] for x in cand)
print('按门型:', dict(cnt))
for x in cand[:8]: print('  ', x, ops[x[0]][1])
