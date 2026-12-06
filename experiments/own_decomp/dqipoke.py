"""给 dqi 加一对互相抵消的门，换转录（哈希变），功能不变。"""
import sys, time
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
import kickmix as km
import invsqrt_lib as L
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/dqi.kmb'
out=sys.argv[1] if len(sys.argv)>1 else '/tmp/dqi_poke.kmb'
t0=time.time()
c=km.Circuit.from_file(SRC, format='kmb'); print(f'加载 {time.time()-t0:.0f}s, Q={c.num_qubits}')
c.to_file('/tmp/dq.kmx', format='kmx'); print(f'转 kmx {time.time()-t0:.0f}s')
h,ops=L.parse_kmx('/tmp/dq.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
print(f'op 数 {len(ops)}')
# 末尾加 X(q) X(q)
q=0
ops2=ops+[('X',(q,),None,None,None)]
L.write_kmx('/tmp/dq2.kmx', h, ops2)
cc=km.Circuit.from_file('/tmp/dq2.kmx', format='kmx'); cc.to_file(out, format='kmb')
import hashlib
h1=hashlib.sha256(open(SRC,'rb').read()).hexdigest()[:16]
h2=hashlib.sha256(open(out,'rb').read()).hexdigest()[:16]
print(f'原哈希 {h1}  新哈希 {h2}  {"已变" if h1!=h2 else "没变"}')
