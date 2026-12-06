"""把 CCX a b t + Z t 换成 CZ a b。用法: replace_pair.py OPIDX [out]"""
import sys
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'/tmp/tb2/invsqrt/tools')
import kickmix as km
import invsqrt_lib as L
SRC='/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb'
def build(idx, out):
    c=km.Circuit.from_file(SRC, format='kmb'); c.to_file('/tmp/rp.kmx', format='kmx')
    h,ops=L.parse_kmx('/tmp/rp.kmx'); ops=[o for o in ops if o[0]!='INFO_TAG']
    o=ops[idx]; nm,w,bit,cond,ang=o
    assert nm=='CCX', nm
    a,b,t=w
    # 找紧随的相位门（Z on t），容忍中间无条件无关门
    j=None
    for k in range(idx+1, min(idx+60,len(ops))):
        p=ops[k]
        if p[0]=='Z' and p[1]==(t,): j=k; break
        if t in (p[1] or ()): break
    assert j is not None, '找不到紧随的 Z'
    new=[]
    for k,p in enumerate(ops):
        if k==idx: continue                      # 删 CCX
        if k==j: new.append(('CZ',(a,b),None,ops[j][3],None)); continue
        new.append(p)
    L.write_kmx('/tmp/rp2.kmx', h, new)
    cc=km.Circuit.from_file('/tmp/rp2.kmx', format='kmx')
    cc.to_file(out, format='kmb')
    return dict(CCX=dict(cc.operation_statistics()).get('CCX',0))
if __name__=='__main__':
    print(build(int(sys.argv[1]), sys.argv[2] if len(sys.argv)>2 else '/tmp/rep.kmb'))
