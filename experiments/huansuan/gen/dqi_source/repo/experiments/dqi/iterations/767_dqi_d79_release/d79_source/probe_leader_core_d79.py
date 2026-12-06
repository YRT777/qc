"""Inspect the recovered public converter's source contract, without emission."""
from pathlib import Path
import hashlib
import importlib.util
import inspect
import json
import sys
HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1]
BASE = HERE/'inputs/atakan_base/datasets/qcc-dqi-nonempty-projective-lean-source-v3/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source'
sys.path[:0] = [str(KIT), str(KIT/'host_provided/kickmix'), str(BASE), str(BASE/'research/production')]
from src.job_control import job_resources
with job_resources('cpu', ram_gib=1, cores=1, timeout=120, root=KIT):
    import kickmix as km
    sys.modules['circ'] = km
    import selected
    cv = selected.scalar_compact_v3.converter_of(selected.decode)
    core = dict(zip(cv.__code__.co_freevars, cv.__closure__))['core'].cell_contents
    short = core.__globals__
    solver = short['old'].look_solve
    data = dict(converter=repr(cv), core=inspect.getsource(core),
                solver=inspect.getsource(solver),
                short_keys=sorted(short), solver_keys=sorted(solver.__globals__),
                source_files=[])
    for name in ['bez_lookahead','_bez_monic','look_root_cached']:
        fn=short.get(name) or getattr(short['old'],name,None)
        if callable(fn):
            data[name] = inspect.getsource(fn)
    for name,m in list(sys.modules.items()):
        f=getattr(m,'__file__',None)
        if f and Path(f).is_relative_to(BASE) and Path(f).is_file():
            data['source_files'].append(dict(module=name,path=str(Path(f).relative_to(BASE)),
                sha256=hashlib.sha256(Path(f).read_bytes()).hexdigest()))
    (HERE/'evidence/leader_core_probe.json').write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({k:v for k,v in data.items() if k!='source_files'},indent=2))
