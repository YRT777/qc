"""对每个候选经典位：删掉它控制的所有 op（含 PUSH/POP 整段），用秒级评估器判存活。"""
import sys, re
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
import kickmix as km
import invsqrt_lib as L
sys.path.insert(0,'experiments/own_decomp')
from fast_eval import evaluate

SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/sw.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/sw.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
rng=np.random.default_rng(3); xs=rng.integers(1,3133453,256).tolist()

def bits_of(o):  # 该 op 涉及的条件位
    nm,w,bit,cond,ang=o
    out=[]
    if cond is not None: out.append(cond)
    return out

def run(keep):
    L.write_kmx('/tmp/sw2.kmx', h, keep)
    cc=km.Circuit.from_file('/tmp/sw2.kmx', format='kmx')
    back,ph=evaluate(cc,xs)
    return int((back==np.array(xs)).sum()), np.array(ph)

base_ok,_=run(ops)
print(f'基准 x 复原 {base_ok}/{len(xs)}')

targets=['b1408','b606','b650','b694','b738','b782','b826','b870','b914','b958']
for t in targets:
    keep=[o for o in ops if t not in bits_of(o)]
    ok,ph=run(keep)
    print(f'  删 {t}: x复原 {ok:3d}/{len(xs)}  {"存活" if ok==len(xs) else "破坏"}')
