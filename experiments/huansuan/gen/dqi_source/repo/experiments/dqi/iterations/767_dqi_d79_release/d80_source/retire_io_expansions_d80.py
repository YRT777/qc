"""Retire only exact owned working expansions; retain compressed primary bytes.

This is the same verified-duplicate procedure retained in D79. Every removed
file is first checked against its compressed counterpart and logged. Programs,
fit state, native checks, and the full checked candidate remain untouched.
"""
import hashlib,json,lzma,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def raw_hash(path,compressed=False):
    with (lzma.open(path,'rb') if compressed else path.open('rb')) as f:return hashlib.file_digest(f,'sha256').hexdigest()
cases=[]
for root in (HERE/'work/memory').glob('*'):
    raw=root/'synthetic.kmx';packed=root/'synthetic.kmx.xz'
    if raw.exists():cases.append((raw,packed))
    raw=root/'original.kmb';packed=root/'original.kmb.xz'
    if raw.exists() and not packed.exists():
        with raw.open('rb') as a,lzma.open(packed,'wb',preset=1) as b:shutil.copyfileobj(a,b,1<<20)
    for name in ('original.kmb','read_path.kmb','read_object.kmb'):
        if (root/name).exists():cases.append((root/name,packed))
for name in sys.argv[1:]:
    assert name.replace('_','').isalnum()
    root=HERE/'work/trials'/name
    receipt=json.loads((root/'receipt.json').read_text())
    assert len(receipt['steps'])==2 and all(s['returncode']==0 for s in receipt['steps'])
    for raw in (root/'scratch').glob('*/*.uncompressed'):
        cases.append((raw,raw.with_name(raw.name.removesuffix('.uncompressed'))))
    raw=root/'backbone.kmb'
    if raw.exists():cases.append((raw,root/'cache/backbone/dqi.kmb.xz'))
for raw,packed in cases:
    assert raw.resolve().is_relative_to(HERE/'work') and packed.resolve().is_relative_to(HERE/'work')
    first,second=raw_hash(raw),raw_hash(packed,True);assert first==second
    row=dict(raw_path=str(raw.relative_to(HERE)),compressed_path=str(packed.relative_to(HERE)),raw_sha256=first,
             raw_bytes=raw.stat().st_size,compressed_bytes=packed.stat().st_size,
             action='retire verified redundant working expansion; compressed primary retained')
    with (HERE/'evidence/lossless_storage.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
    raw.unlink();print(json.dumps(row),flush=True)
