"""Local paths, host loading and file checksums."""
from __future__ import annotations
import hashlib,json,os,sys,types
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
HOST_PROVIDED=ROOT/'host_provided'


def prepare():
    sys.dont_write_bytecode=True
    for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
    for path in (HOST_PROVIDED/'verifiers',HOST_PROVIDED/'kickmix'):
        value=str(path)
        if value not in sys.path:sys.path.insert(0,value)


def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()


def repository_path(root,value):
    """Resolve a repository-relative input without permitting escapes."""
    root=Path(root).resolve();path=Path(value)
    if path.is_absolute() or not (root/path).resolve().is_relative_to(root):
        raise ValueError(f'Expected a repository-relative path: {value}')
    result=root/path
    # Older evidence keeps its original paths and hashes after trial grouping.
    if not result.exists() and len(path.parts)>=4 and path.parts[0]=='experiments':
        task,trial=path.parts[1:3]
        if task in ('isr','dqi','chemistry') and trial[:3].isdigit():
            matches=[p.joinpath(*path.parts[3:]) for p in
                     (root/'experiments'/task/'iterations').glob(f'*/trials/{trial}')]
            matches=[p for p in matches if p.exists()]
            if len(matches)>1:raise ValueError(f'Ambiguous historical trial path: {value}')
            if matches:
                if not matches[0].resolve().is_relative_to(root):
                    raise ValueError(f'Expected a repository-relative path: {value}')
                return matches[0]
    return result


def file_record(path,root=ROOT):
    path=Path(path).resolve();root=Path(root).resolve()
    return {'path':str(path.relative_to(root)),'sha256':sha256(path)}


def checked_record(record,root=ROOT):
    path=repository_path(root,record['path'])
    if sha256(path)!=record['sha256']:
        raise ValueError(f'Checksum mismatch: {record["path"]}')
    return path


def host_metric():
    """Load the original host readers/scorer without modifying the notebook."""
    prepare();path=HOST_PROVIDED/'google-quantum-ai-metric.ipynb'
    notebook=json.loads(path.read_text());module=types.ModuleType('host_metric')
    source='\n\n'.join(''.join(c['source']) for c in notebook['cells'] if c['cell_type']=='code')
    exec(compile(source,str(path),'exec'),module.__dict__)
    return module


def source_fingerprint(task):
    """Checksum the current task package and shared generation code."""
    paths=sorted((ROOT/'src'/task).rglob('*.py'))+[ROOT/'src/runtime.py',ROOT/'src/lookup.py',ROOT/'src/cli.py']
    h=hashlib.sha256()
    for path in paths:h.update(str(path.relative_to(ROOT)).encode()+b'\0'+path.read_bytes())
    return h.hexdigest()
