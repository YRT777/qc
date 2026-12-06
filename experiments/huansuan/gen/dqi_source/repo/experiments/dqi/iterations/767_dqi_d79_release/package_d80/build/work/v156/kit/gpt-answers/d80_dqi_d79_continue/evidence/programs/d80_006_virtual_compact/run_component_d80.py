"""One bounded D80 component invocation with a fresh output and fixed seed."""
import hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE/'work/repo';KIT=HERE.parents[1]
sys.path.insert(0,str(KIT))
from src.job_control import job_resources
name,mode=sys.argv[1:]
assert name.replace('_','').isalnum()
work=HERE/'work/components'/name;work.mkdir(parents=True,exist_ok=False)
snapshot=work/'programs';snapshot.mkdir()
programs={}
for p in sorted(HERE.glob('*.py')):
    shutil.copyfile(p,snapshot/p.name)
    programs[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
(snapshot/'manifest.json').write_text(json.dumps(programs,indent=2)+'\n')
cfg=json.loads((ROOT/'experiments/dqi/iterations/580_dqi_piece_stack/trials/dqi580_013_replay_config.json').read_text())
cfg['name']=name;cfg['parameters']['output']=os.path.relpath(work/'source',ROOT)
cfg['d80_component_mode']=mode
config=work/'config.json';config.write_text(json.dumps(cfg,indent=2)+'\n')
with job_resources('cpu',ram_gib=0.4,cores=1,timeout=120,root=KIT):
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',D79_SCRATCH=str(work/'scratch'),STAND_IN_TRACKING_EVENTS=str(work/'events.jsonl'))
    argv=[sys.executable,'-B',str(HERE/'source_child_d80.py'),'source',str(config),mode]
    with (work/'component.log').open('x') as log:
        proc=subprocess.Popen(argv,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
        (work/'launch.json').write_text(json.dumps(dict(pid=proc.pid,argv=argv,mode=mode,cores=1,ram_gib=0.4,ram_basis='maximum measured fixed component peak0.18712234497070312 GiB times1.5 =0.2806835174560547, rounded conservatively to0.4 GiB'))+'\n')
        print(json.dumps(dict(pid=proc.pid,path=str(work))),flush=True)
        code=proc.wait()
    print((work/'component.log').read_text(errors='replace')[-8000:],flush=True)
    (work/'returncode.json').write_text(json.dumps(dict(returncode=code))+'\n')
    raise SystemExit(code)
