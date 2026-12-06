"""Bounded source-context setup for the own-core contract probe."""
from pathlib import Path
import json
import os
import subprocess
import sys
HERE=Path(__file__).resolve().parent
ROOT=HERE/'work/repo';KIT=HERE.parents[1]
sys.path.insert(0,str(KIT))
from src.job_control import job_resources
name=sys.argv[1] if len(sys.argv)>1 else 'component_ours_001'
mode=sys.argv[2] if len(sys.argv)>2 else 'component_ours'
assert mode in ('component_ours','component_wide','component_gaps')
assert name.replace('_','').isalnum()
work=HERE/'work'/name;work.mkdir(parents=True,exist_ok=False)
cfg=json.loads((ROOT/'experiments/dqi/iterations/580_dqi_piece_stack/trials/dqi580_013_replay_config.json').read_text())
cfg['name']='d79_'+name;cfg['parameters']['output']=os.path.relpath(work/'source',ROOT)
config=work/'config.json';config.write_text(json.dumps(cfg,indent=2)+'\n')
with job_resources('cpu',ram_gib=1.5,cores=1,timeout=120,root=KIT):
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',D79_SCRATCH=str(work/'scratch'),STAND_IN_TRACKING_EVENTS=str(work/'events.jsonl'))
    code=subprocess.call([sys.executable,'-B',str(HERE/'source_child_d79.py'),'source',str(config),mode],cwd=ROOT,env=env)
    raise SystemExit(code)
