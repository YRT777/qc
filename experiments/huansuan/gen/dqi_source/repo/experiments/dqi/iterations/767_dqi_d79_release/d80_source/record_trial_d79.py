"""Copy a completed owned trial's text evidence and price its native diagnostic.

No circuit mutation, official testing, packaging, submission or salt selection.
The named trial is explicit; this script does not select among random draws.
"""
import argparse
import json
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
R0 = 1.1912604648115832
LEADER_Q, LEADER_T = 901, 343998.34

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('trial')
    ap.add_argument('native_log')
    args = ap.parse_args()
    assert args.trial.replace('_','').isalnum()
    source = HERE/'work/trials'/args.trial
    dest = HERE/'evidence/trials'/args.trial
    native = HERE/'evidence'/args.native_log
    assert native.resolve().is_relative_to(HERE/'evidence')
    receipt = json.loads((source/'receipt.json').read_text())
    assert len(receipt['steps']) == 2 and all(x['returncode'] == 0 for x in receipt['steps'])
    assert len(receipt['sha256']) == 64
    check = json.loads(native.read_text())
    assert Path(check['kmb']).resolve() == (source/'candidate.kmb').resolve()
    assert check['shots'] == 4096
    dest.mkdir(parents=True, exist_ok=True)
    for name in ['receipt.json','source_config.json','endpoint_config.json','source.log','endpoint.log']:
        shutil.copy2(source/name,dest/name)
    results = {}
    for sub in ['backbone','final']:
        root = source/'cache'/sub
        for name in ['result.json','initial.json','piece_emission.json','d79_v150_parts.json',
                     'd79_wide_tensor.json','d79_tensor_borders.json','d79_source_shear.json','width.json']:
            if (root/name).exists():
                shutil.copy2(root/name,dest/(sub+'_'+name))
        results[sub] = json.loads((root/'result.json').read_text())
    q, t = check['Q'], check['mean_T']
    threshold = LEADER_Q**2*LEADER_T/q**2
    result = dict(trial=args.trial,mode=receipt['mode'],sha256=receipt['sha256'],native=check,
        comparator=dict(identity='leader file A',sha256_prefix='2c043a9afc55a640',
            Q=LEADER_Q,mean_T_fixed_four_banks=LEADER_T,source='evidence/leader_split.md'),
        equal_R=dict(R0=R0,Q_squared_T=q*q*t,threshold_T_at_Q=threshold,
            T_above_threshold=t-threshold,bill_ratio=q*q*t/(LEADER_Q**2*LEADER_T),
            target_met=q*q*t<LEADER_Q**2*LEADER_T),
        fits={k:dict(sha256=v['sha256'],T_static=v['T_static'],retention=v['retention'],
                     peak_ram_gib=v['peak_ram_gib'],seconds=v['seconds']) for k,v in results.items()},
        scope='Complete generator plus both fits; own 4096-shot diagnostic only; no official result or promotion')
    (dest/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ['trial','sha256','equal_R']},indent=2))

if __name__ == '__main__':
    main()
