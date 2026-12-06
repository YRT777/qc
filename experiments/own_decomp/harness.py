"""用验证器的目标/容差/单位换算，全量判一个电路是否过。"""
import sys, hashlib, importlib.util
import numpy as np
sys.path.insert(0,'data/raw/verifiers/invsqrt')
sys.path.insert(0,'experiments/own_decomp')
import kickmix as km
from fast_eval import to_bits

spec_path='data/raw/verifiers/invsqrt/verify_submission_invsqrt.py'
import types
def load_mod():
    spec=importlib.util.spec_from_file_location('vero', spec_path)
    m=importlib.util.module_from_spec(spec)
    sys.modules['vero']=m
    spec.loader.exec_module(m)
    return m
V=load_mod()

def run(path, n_all=3133452, chunk=400000, salt=''):
    c=km.Circuit.from_file(path, format='kmb')
    h=hashlib.sha256(open(path,'rb').read()).hexdigest()
    seed=V._initial_seed(h, salt)
    bad=[]; worst=0.0
    for s in range(1,n_all+1,chunk):
        e=min(s+chunk,n_all+1); xs=np.arange(s,e,dtype=np.uint64); n=len(xs)
        sim=km.Simulator(batch_size=n, debug_print=False, counting_operations=True, seed=seed)
        sim.clear_for_shot()
        b=to_bits(xs)
        for i in range(b.shape[0]): sim.write_across_shots(km.q(i), b[i])
        sim.do(c)
        ph=np.array([V.half_turns_to_units(sim.read_shot_phase(i)) for i in range(n)], dtype=np.uint64)
        return ph, xs
    return None,None

if __name__=='__main__':
    ph,xs=run(sys.argv[1])
    print('相位样本', ph[:3], 'x', xs[:3])
