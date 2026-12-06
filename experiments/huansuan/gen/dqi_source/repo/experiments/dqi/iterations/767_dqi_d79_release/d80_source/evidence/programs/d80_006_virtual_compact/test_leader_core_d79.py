"""Price and check the public leader-base half-Euclid core at our explicit root.

This is a component experiment, not a complete DQI circuit. The reference is
the exact Bezout matrix over the host GF4096, on fixed own diagnostic inputs.
"""
from pathlib import Path
import json
import sys
import time
import numpy as np
HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1]
BASE = HERE/'inputs/atakan_base/datasets/qcc-dqi-nonempty-projective-lean-source-v3/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source'
sys.path[:0] = [str(KIT),str(KIT/'host_provided/kickmix'),str(BASE),str(BASE/'research/production')]
SEED = 2026112079

def bits(v):
    return ((v[:,:,None] >> np.arange(12)) & 1).astype(bool).transpose(1,2,0).reshape(-1,len(v))
def words(v,n):
    return (v.reshape(n,12,-1).astype(np.int64)*(1<<np.arange(12))[None,:,None]).sum(1).T

def reference(F,f,g,rhss):
    n=len(g);M=[[0]*n for _ in range(n)]
    for i in range(1,n+1):
        for j in range(i):
            c=F.mul(int(f[i]),int(g[j]))
            if i<n:c^=F.mul(int(f[j]),int(g[i]))
            for k in range(j,i):M[k][i+j-1-k]^=c
    rows=[M[i]+[int(r[i]) for r in rhss] for i in range(n)]
    for i in range(n):
        pivot=next(j for j in range(i,n) if rows[j][i])
        rows[i],rows[pivot]=rows[pivot],rows[i]
        inv=F.invert(rows[i][i]);rows[i]=[F.mul(x,inv) for x in rows[i]]
        for j in range(n):
            if i==j:continue
            c=rows[j][i]
            if c:rows[j]=[x^F.mul(c,y) for x,y in zip(rows[j],rows[i])]
    return [[rows[j][n+i] for j in range(n)] for i in range(2)]

def main():
    variant=sys.argv[1] if len(sys.argv)>1 else 'selected'
    assert variant in ('selected','unfused','paired')
    target=HERE/'evidence'/('leader_core_component.json' if variant=='selected' else 'leader_core_'+variant+'.json')
    if variant!='selected':assert not target.exists(),target
    from src.job_control import job_resources
    with job_resources('cpu',ram_gib=1.2,cores=1,timeout=120,root=KIT):
        import kickmix as km
        sys.modules['circ']=km
        import selected
        if variant=='selected':
            cv=selected.scalar_compact_v3.converter_of(selected.decode)
            core=dict(zip(cv.__code__.co_freevars,cv.__closure__))['core'].cell_contents
            solve=core.__globals__['old'].look_solve
            construction={'mode':'selected'}
        else:
            from leader_unfused_d79 import make
            solve,construction=make(km,variant)
        print(json.dumps(construction),flush=True)
        circuit={};regs={}
        for mode in ('forward','round'):
            b=km.CircuitBuilder()
            f=[b.alloc_qubits(12) for _ in range(18)]
            g=[b.alloc_qubits(12) for _ in range(17)]
            rs=[[b.alloc_qubits(12) for _ in range(17)] for _ in range(2)]
            spare=b.alloc_qubits(25)  # untouched outer context: 853 total entry
            phase={k:{} for k in ['a','q','heads','gap_flags','given_gap','incoming_gap','return_mask','returned_gap','held_gap']}
            phase['_short_monic']=False
            solve(b,f,g,rs,reverse=False,phase=phase)
            fwd_live=b.num_allocated_qubits
            if mode=='round':
                solve(b,f,g,rs,reverse=True,phase=phase)
                assert b.num_allocated_qubits==853,(b.num_allocated_qubits,phase)
                assert not any(v for v in phase.values() if isinstance(v,dict)),phase
            circuit[mode]=b.finish_circuit()
            regs[mode]=km.array([q for w in f+g+rs[0]+rs[1] for q in w])
            print(mode,'Q',circuit[mode].num_qubits,'T_static',circuit[mode].operation_statistics().num_toffoli_like,'forward_live',fwd_live,flush=True)
        rng=np.random.default_rng(SEED)
        values=rng.integers(0,4096,size=(64,69),dtype=np.int64)
        values[:,17]=rng.integers(1,4096,size=64)
        values[:,34]=rng.integers(1,4096,size=64)
        F=km.GF2Field(12)
        expected=values.copy()
        for i,v in enumerate(values):
            expected[i,35:]=np.array(reference(F,v[:18],v[18:35],[v[35:52],v[52:69]])).ravel()
        result=dict(seed=SEED,shots=64,entry_live=853,scope='component, own generic inputs, not DQI verification',construction=construction,rows=[])
        for mode,c in circuit.items():
            sim=km.Simulator(batch_size=64,debug_print=False,counting_operations=True,seed=SEED+1)
            sim.use_same_registers_as(c)
            sim.write_across_shots(regs[mode],bits(values));sim.do(c)
            got=words(sim.read_across_shots(regs[mode]),69)
            wanted=expected if mode=='forward' else values
            row=dict(mode=mode,Q=c.num_qubits,value_failures=int(np.any(got!=wanted,axis=1).sum()),
                     mean_T=sim.operation_statistics().num_toffoli_like/64)
            if mode=='round':
                row['phase_failures']=int(np.asarray(sim.read_phase_flipped_across_shots()).sum())
                row['scratch_failures']=int(sim.read_across_shots(km.array([km.q(i) for i in range(828,c.num_qubits)])).any(axis=0).sum())
            result['rows'].append(row);print(json.dumps(row),flush=True)
        target.write_text(json.dumps(result,indent=2)+'\n')
        assert all(r['value_failures']==0 and not r.get('phase_failures',0) and not r.get('scratch_failures',0) for r in result['rows']),result

if __name__=='__main__':main()
