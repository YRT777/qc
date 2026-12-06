"""Derive D80 drivers from pinned, retained D79 files; explicit text changes only."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
source=(HERE/'source_child_d79.py').read_text()
assert source.count('from hooks_d79 import install') == 1
source=source.replace('from hooks_d79 import install','from hooks_d80 import install')
(HERE/'source_child_d80.py').write_text(source)
source=(HERE/'build_d79.py').read_text()
source=source.replace("str(HERE / 'source_child_d79.py')", "str(HERE / 'source_child_d80.py')")
source=source.replace('comparator=dict(Q=901, T_fixed_bank=343998.34)', "comparator=dict(Q=890, T_native=359813.468, raw_sha256='8e0bcf4622c2866b7046ffb5c0ae6a234eb0a8fc4ce2e5f3de8103e7ad681b4e')")
source=source.replace("if mode == 'control580':", "if mode == 'control_d79':")
source=source.replace("if mode == 'control580' and", "if mode == 'control_d79' and")
source=source.replace('b8214c287fa4bc616413159ac1c7ed6fa4f2337d8e405e5aa90ecc864b1dec80','8e0bcf4622c2866b7046ffb5c0ae6a234eb0a8fc4ce2e5f3de8103e7ad681b4e')
(HERE/'build_d80.py').write_text(source)
source=(HERE/'source_shear_d79.py').read_text()
assert source.count('def install(context):')==1
source=source.replace('def install(context):','def install(context, *, expected_calls=4):')
old="assert stats['calls']==4 and stats['cells']==8 and stats['T_removed']==96,stats"
assert source.count(old)==1
source=source.replace(old,"assert stats['calls']==expected_calls and stats['cells']==2*expected_calls and stats['T_removed']==24*expected_calls,stats")
source=source.replace("dict(identity_cases=cases,calls=0", "dict(expected_calls=expected_calls,identity_cases=cases,calls=0")
(HERE/'source_shear_d80.py').write_text(source)
