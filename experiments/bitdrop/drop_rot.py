"""删指定 op，转 kmb，全量判。用法: drop_rot.py OPIDX [out]"""
import sys, math
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
import kickmix as km, invsqrt_lib as L
def build(idx,out):
    c=km.Circuit.from_file('/tmp/kz/u/invsqrt.kmb', format='kmb'); c.to_file('/tmp/dr.kmx', format='kmx')
    h,ops=L.parse_kmx('/tmp/dr.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
    print('删除:', ops[idx])
    keep=ops[:idx]+ops[idx+1:]
    L.write_kmx('/tmp/dr2.kmx', h, keep)
    cc=km.Circuit.from_file('/tmp/dr2.kmx', format='kmx'); cc.to_file(out, format='kmb')
    print('写出', out)
if __name__=='__main__':
    build(int(sys.argv[1]), sys.argv[2])
