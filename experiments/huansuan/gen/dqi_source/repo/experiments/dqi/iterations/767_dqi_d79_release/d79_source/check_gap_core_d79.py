"""Deterministic forced Euclidean-gap panel at the real 865-wire core entry.

Build coprime polynomials backwards from a constant final remainder. Omitting
degrees forces chosen gap-two charts; no adjacent degree omissions are used.
Compare both the unmodified core and the D79 source composition with the
independent Bezout solver, and test phase and every scratch wire separately.
"""
import json,resource
from pathlib import Path
import numpy as np
from test_leader_core_d79 import HERE,SEED,bits,words,reference

def fixtures(F):
    rng=np.random.default_rng(SEED)
    panels=[()] + [(k,) for k in range(16,0,-1)]
    panels += [(k,k-2) for k in range(16,2,-1)] + [(9,7,5),(8,6,4)]
    rows=[];labels=[]
    def poly(n):
        a=list(map(int,rng.integers(0,4096,size=n+1)))
        a[-1]=int(rng.integers(1,4096));return a
    def product(a,b):
        z=[0]*(len(a)+len(b)-1)
        for i,x in enumerate(a):
            for j,y in enumerate(b):z[i+j]^=F.mul(x,y)
        return z
    for missing in panels:
        degrees=[d for d in range(17,-1,-1) if d not in missing]
        assert all(a-b in (1,2) for a,b in zip(degrees,degrees[1:]))
        for rep in range(4):
            rem={len(degrees)-1:poly(0),len(degrees)-2:poly(degrees[-2])}
            for i in range(len(degrees)-3,-1,-1):
                z=product(poly(degrees[i]-degrees[i+1]),rem[i+1])
                for j,x in enumerate(rem[i+2]):z[j]^=x
                assert len(z)==degrees[i]+1 and z[-1]
                rem[i]=z
            f=rem[0];g=rem[1]+[0]*(17-len(rem[1]))
            rows.append(f+g+list(map(int,rng.integers(0,4096,size=34))))
            labels.append(dict(omitted_degrees=list(missing),replica=rep))
    return np.array(rows,dtype=np.int64),labels

def run(context):
    P,km=context['P'],context['km']
    values,labels=fixtures(km.GF2Field(12));shots=len(values)
    target=HERE/'evidence/gap_core_result.json';assert not target.exists()
    (HERE/'evidence/gap_core_inputs.json').write_text(json.dumps(dict(seed=SEED,labels=labels,values=values.tolist()))+'\n')
    wanted=values.copy();F=km.GF2Field(12)
    for i,v in enumerate(values):
        wanted[i,35:]=np.array(reference(F,v[:18],v[18:35],[v[35:52],v[52:69]])).ravel()
    result=dict(seed=SEED,shots=shots,entry_live=865,scope='stronger component contract, not host-law DQI verification',rows=[])
    for variant in ('control580','wide_source_shear'):
        if variant=='wide_source_shear':
            from wide_tensor_d79 import install as wide
            from source_shear_d79 import install as shear
            wide(context);shear(context)
        for mode in ('forward','round'):
            b=km.CircuitBuilder();b.set_max_qubits(890)
            f=[b.alloc_qubits(12) for _ in range(18)]
            g=[b.alloc_qubits(12) for _ in range(17)]
            rs=[[b.alloc_qubits(12) for _ in range(17)] for _ in range(2)]
            pad=b.alloc_qubits(37)
            w=P.NewOuter.GaugeLender(b,pad[-1]);phase=P.NewCore.PhaseContext(w)
            phase.gauge_carrier=P.NewOuter.GaugeCarrier(w,pad[-1],pad[:12]);phase.gauge_h_requeries=0
            P.NewCore.emit(w,f,g,rs,True,phase,False)
            if mode=='round':
                P.NewCore.emit(w,f,g,rs,False,phase,True)
                assert b.num_allocated_qubits==865
                assert not phase.beta and not phase.flags and not phase.quotients
            c=b.finish_circuit();del b,w,phase
            reg=km.array([q for a in f+g+rs[0]+rs[1] for q in a])
            sim=km.Simulator(batch_size=shots,debug_print=False,counting_operations=True,seed=SEED+1)
            sim.use_same_registers_as(c);sim.write_across_shots(reg,bits(values));sim.do(c)
            got=words(sim.read_across_shots(reg),69)
            fail=np.any(got!=(wanted if mode=='forward' else values),axis=1)
            row=dict(variant=variant,mode=mode,Q=c.num_qubits,mean_T=sim.operation_statistics().num_toffoli_like/shots,
                     value_failures=int(fail.sum()),failed_value_cases=[labels[i] for i in np.flatnonzero(fail)])
            if mode=='round':
                row['phase_failures']=int(np.asarray(sim.read_phase_flipped_across_shots()).sum())
                row['scratch_failures']=int(sim.read_across_shots(km.array([km.q(i) for i in range(828,c.num_qubits)])).any(axis=0).sum())
            result['rows'].append(row);print(json.dumps(row),flush=True)
            target.write_text(json.dumps(result,indent=2)+'\n')
            del sim,c
    result['peak_ram_gib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20
    target.write_text(json.dumps(result,indent=2)+'\n')
    assert all(not r['value_failures'] and not r.get('phase_failures',0) and not r.get('scratch_failures',0) for r in result['rows']),result
