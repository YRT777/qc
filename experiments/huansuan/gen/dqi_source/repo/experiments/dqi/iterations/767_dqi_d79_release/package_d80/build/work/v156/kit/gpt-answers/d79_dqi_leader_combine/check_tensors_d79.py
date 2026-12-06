"""All-input symbolic checks for the donor tensors used by D79; no salts."""
from pathlib import Path
import json
import sys
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE/'inputs/leader/gen/dqi/tools'), str(HERE.parents[1])]
from src.job_control import job_resources
import dqi_int_prek as P
import dqi_int_fdots as D
with job_resources('cpu', ram_gib=.5, cores=1, timeout=120, root=HERE.parents[1]):
    P._test()
    D._test()
    (HERE/'evidence/tensor_identity.json').write_text(json.dumps(dict(
        status='PASS', method='exact bilinear basis identities and symbolic rank-one gate simulation',
        qubits_added=0, hmr_added=0, resets_added=0, sizes=[2,3,4],
        source='ThemBones/R81 dqi_int_prek.py and dqi_int_fdots.py original self-tests',
        external_sampling_seed=None),indent=2)+'\n')
