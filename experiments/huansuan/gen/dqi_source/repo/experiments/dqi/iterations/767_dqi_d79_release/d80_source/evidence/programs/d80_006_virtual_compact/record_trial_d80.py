"""Bank complete source/fit/native evidence against the frozen D79 comparator."""
import hashlib,json,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;KIT=HERE.parents[1]
sys.path.insert(0,str(KIT))
from src.scoring import contribution
R0=1.1912604648115832
Q0,T0=890,359813.468
name=sys.argv[1];assert name.replace('_','').isalnum()
root=HERE/'work/trials'/name;out=HERE/'evidence/trials'/name;out.mkdir(parents=True,exist_ok=True)
receipt=json.loads((root/'receipt.json').read_text());native=json.loads((root/'native.json').read_text())
assert len(receipt['steps'])==2 and all(s['returncode']==0 for s in receipt['steps'])
assert native['shots']==4096 and Path(native['kmb']).resolve()==(root/'candidate.kmb').resolve()
with (root/'candidate.kmb').open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==receipt['sha256']
for filename in ('receipt.json','source_config.json','endpoint_config.json','source.log','endpoint.log','native.json','native.stderr.log'):
    shutil.copyfile(root/filename,out/filename)
fits={}
for stage in ('backbone','final'):
    folder=root/'cache'/stage
    for p in folder.glob('*.json*'):
        if p.stat().st_size<=200000 and not p.name.startswith('generated_'):shutil.copyfile(p,out/(stage+'_'+p.name))
    fits[stage]=json.loads((folder/'result.json').read_text())
assert fits['final']['sha256']==receipt['sha256']
q,t=native['Q'],native['mean_T'];base_bill=R0*Q0**2*T0;bill=R0*q*q*t
summary=dict(trial=name,mode=receipt['mode'],raw_sha256=receipt['sha256'],native=native,
 comparator=dict(trial='D79 trial010',Q=Q0,mean_T=T0,raw_sha256='8e0bcf4622c2866b7046ffb5c0ae6a234eb0a8fc4ce2e5f3de8103e7ad681b4e'),
 diagnostic=dict(mean_T_saved=T0-t,complete_cost_ratio=bill/base_bill,common_R=R0,common_R_bill=round(bill),
  baseline_common_R_bill=round(base_bill),common_R_bill_saved=round(base_bill)-round(bill),
  local_reference_contribution_delta=contribution('dqi',bill)-contribution('dqi',base_bill),
  brief_approximate_total_delta=(T0-t)/370*.01),
 passes=bool(q<=890 and t<T0 and not native['value_failures'] and not native['phase_failures']),
 fits={k:dict(raw_sha256=v['sha256'],T_static=v['T_static'],retention=v['retention'],peak_ram_gib=v['peak_ram_gib']) for k,v in fits.items()},
 scope='Complete source build and both inherited fits; own 4096-shot native diagnostic; no official result, R measurement, packaging or submission')
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
