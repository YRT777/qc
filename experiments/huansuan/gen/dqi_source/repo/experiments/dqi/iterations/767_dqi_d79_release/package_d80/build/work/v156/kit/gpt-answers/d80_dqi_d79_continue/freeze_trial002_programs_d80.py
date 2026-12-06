"""Recover exact launch-time program bytes, validating every recorded SHA256.

The only reconstructions undo explicit subsequent hook additions. A hash
mismatch stops; it is never accepted as a recovered program version.
"""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
trial=HERE/'work/trials/d80_002_combined_lowmem'
receipt=json.loads((trial/'receipt.json').read_text())
dest=HERE/'evidence/programs/d80_002_combined_lowmem';dest.mkdir(parents=True,exist_ok=True)
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
for name,wanted in receipt['program_sha256'].items():
    candidates=[(HERE/name).read_text()]
    candidates += [p.read_text() for p in (HERE/'evidence/versions').glob(name.removesuffix('.py')+'*.py')]
    if name=='hooks_d80.py':
        s=candidates[0]
        s=s.replace("if mode in ('transpose11_shear','transpose11_scalar_leaf','transpose11_scalar_leaf_loan'):","if mode in ('transpose11_shear','transpose11_scalar_leaf'):")
        s=s.replace("if mode in ('transpose11_scalar_leaf','transpose11_scalar_leaf_loan'):","if mode=='transpose11_scalar_leaf':")
        s=s.replace("        if mode=='transpose11_scalar_leaf_loan':\n            from scalar_flag_loan_d80 import install as loan\n            state['scalar_flag_loan']=loan(context)\n",'')
        s=s.replace("    if mode=='component_scalar_loan':\n        from check_gap_d80 import run\n        run(context,'transpose11_scalar_leaf_loan')\n        raise SystemExit(0)\n",'')
        candidates.append(s)
    if name=='check_gap_d80.py':
        s=candidates[0].replace("            elif change=='transpose11_scalar_leaf_loan':\n                from transpose_window_d80 import install as window\n                from scalar_leaf_d80 import install as leaf\n                from scalar_flag_loan_d80 import install as loan\n                window(context)\n                leaf(context)\n                loan(context)\n",'')
        candidates.append(s)
    matching=[s for s in candidates if digest(s)==wanted]
    assert matching,(name,wanted,[(digest(s),len(s)) for s in candidates])
    (dest/name).write_text(matching[0])
(dest/'manifest.json').write_text(json.dumps(receipt['program_sha256'],indent=2)+'\n')
print(json.dumps(dict(programs=len(receipt['program_sha256']),status='all launch-time SHA256 identities recovered')))
