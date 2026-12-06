"""Retire only exact expanded duplicates; compressed primary payloads stay intact.

No circuit content is modified. Both raw and compressed streams must hash to
the recorded identity before removing the redundant expansion. Reinflate with
lzma.open(saved_compressed_path, 'rb') to reproduce the original raw payload.
"""
from pathlib import Path
import hashlib,json,lzma
HERE=Path(__file__).resolve().parent
cases=[('d79_001_control580','backbone','cache/backbone/dqi.kmb.xz'),
       ('d79_001_control580','candidate','cache/final/dqi.kmb.xz'),
       ('d79_002_tensor_borders','backbone','cache/backbone/dqi.kmb.xz')]
ledger=HERE/'evidence/lossless_storage.jsonl'
for name,stem,packed in cases:
    root=HERE/'work/trials'/name
    raw=root/(stem+'.kmb');compressed=root/packed
    receipt=json.loads((root/'receipt.json').read_text())
    expected=receipt['backbone_sha256' if stem=='backbone' else 'sha256']
    with raw.open('rb') as f:raw_sha=hashlib.file_digest(f,'sha256').hexdigest()
    with lzma.open(compressed,'rb') as f:packed_sha=hashlib.file_digest(f,'sha256').hexdigest()
    assert raw_sha==packed_sha==expected,(raw,raw_sha,packed_sha,expected)
    row=dict(raw_path=str(raw.relative_to(HERE)),compressed_path=str(compressed.relative_to(HERE)),
             raw_sha256=expected,raw_bytes=raw.stat().st_size,compressed_bytes=compressed.stat().st_size,
             action='retire exact expanded duplicate; compressed primary retained')
    with ledger.open('a') as f:f.write(json.dumps(row)+'\n')
    raw.unlink()
    print(json.dumps(row),flush=True)
