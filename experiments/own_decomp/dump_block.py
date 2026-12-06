import sys
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km
c=km.Circuit.from_file('/tmp/goodpjw2008_qcc-shorter-chemistry-loaders-lb-33-40294/u/invsqrt.kmb', format='kmb')
s=str(c); s0=s.find("'''"); body=s[s0+3:s.rfind("'''")]
ops=[l.strip() for l in body.split('\n') if l.strip()]
bit=sys.argv[1] if len(sys.argv)>1 else 'b606'
hits=[(i,o) for i,o in enumerate(ops) if bit in o]
print(f'{bit}: {len(hits)} 处引用')
prev=None
for i,o in hits:
    if prev is not None and i-prev>1: print('   ...')
    print(f'  {i:6d}  {o[:70]}')
    prev=i
