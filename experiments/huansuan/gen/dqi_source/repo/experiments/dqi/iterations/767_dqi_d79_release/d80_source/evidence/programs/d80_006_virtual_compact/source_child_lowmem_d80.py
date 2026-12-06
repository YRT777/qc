"""Scoped D79 invocation of the frozen v580 source/endpoint.

Only scratch/output routing and the reviewed 648 tracking stand-in differ in
control mode. Scientific changes belong to explicitly named source hooks.
Credit: the lineage starting from Syed Asad Ali, Ertuğrul Özer and Areeb Ali.
"""
import importlib.util
import os
from pathlib import Path
import sys
import types

HERE = Path(__file__).resolve().parent
ROOT = HERE / 'work/repo'
sys.path[:0] = [str(HERE), str(ROOT)]
pkg = ROOT / 'experiments/dqi/iterations/648_dqi_release_580/package/build'
spec = importlib.util.spec_from_file_location('stand_d79', pkg / 'stand_in_tracking.py')
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)

def module(name, package=False, **attrs):
    m = types.ModuleType(name)
    m.__dict__.update(attrs)
    if package:
        m.__path__ = []
    sys.modules[name] = m
    return m

wf = module('src.experiment_tracking.workflow', _emit=S._emit, parameters=S.parameters,
            measure=S.measure, artifact=S.artifact, stop=S.workflow_stop)
rt = module('src.experiment_tracking.dqi.runtime', process=S.process, endpoint=S.endpoint,
            stop=S.runtime_stop, candidate=S.candidate, intervention=S.intervention)
dq = module('src.experiment_tracking.dqi', True, runtime=rt)
module('src.experiment_tracking', True, workflow=wf, dqi=dq)
kind, config, mode = sys.argv[1:]
assert kind in ('source', 'endpoint')
path = ROOT / 'experiments/dqi/iterations/580_dqi_piece_stack' / (
    'build_v580h.py' if kind == 'source' else 'endpoint_v580b.py')
source = path.read_text()
assert source.count("Path('/dev/shm/dqi580')") == 1
source = source.replace("Path('/dev/shm/dqi580')", 'Path(' + repr(os.environ['D79_SCRATCH']) + ')')
def apply_hooks(context):
    if mode == 'control580':
        return {}
    from hooks_d80 import install
    return install(context, mode)
if kind == 'source':
    anchor = "write('piece_bindings.json',piece_states)"
    assert source.count(anchor) == 1
    source = source.replace(anchor, anchor + '\nd79_hooks=apply_hooks(globals())')
# Install only after the pinned loader is imported in the executed source.
io_anchor='spec.loader.exec_module(lossless)'
assert source.count(io_anchor)==1
source=source.replace(io_anchor,io_anchor+"\nfrom lowmem_io_d80 import install as install_d80_io\ninstall_d80_io(lossless,out/'lowmem_io.jsonl')")
sys.argv = [str(path), config]
exec(compile(source, str(path), 'exec'), {
    '__name__': '__main__', '__file__': str(path), 'apply_hooks': apply_hooks})
