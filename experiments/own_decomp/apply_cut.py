"""删掉指定经典位控制的全部 op，写出 kmb，交官方验证器判。用法: apply_cut.py 1408 [out]"""
import sys
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
import kickmix as km
import invsqrt_lib as L
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
bits=[int(a) for a in sys.argv[1].split(',')]
out=sys.argv[2] if len(sys.argv)>2 else '/tmp/cut.kmb'
c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/ac.kmx', format='kmx')
h,ops=L.parse_kmx('/tmp/ac.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
keep=[o for o in ops if o[3] not in bits]
L.write_kmx('/tmp/ac2.kmx', h, keep)
cc=km.Circuit.from_file('/tmp/ac2.kmx', format='kmx')
cc.to_file(out, format='kmb')
st=dict(cc.operation_statistics())
import os
print(f'删 {len(ops)-len(keep)} 条；CCX={st.get("CCX",0)}；输出 {out} ({os.path.getsize(out)} 字节)')
