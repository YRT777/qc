"""Measure the implicit-monic root separately; not a compatible full-DQI port.

Independent Bezout reference uses f=[17 coefficients,1]. The 12-bit leading
coefficient is implicit, so this interface starts at 841 instead of 853 wires.
The current v580 outer has a variable leading coefficient and cannot simply
drop it. A full port must pay for the representation change.
"""
from pathlib import Path
import json,sys,resource
import numpy as np
from test_leader_core_d79 import HERE,KIT,SEED,bits,words,reference
from src.job_control import job_resources

def main():
    mode=sys.argv[1]
    assert mode in ('unfused','paired')
    target=HERE/'evidence'/('monic_root_'+mode+'.json')
    assert not target.exists()
    with job_resources('cpu',ram_gib=1.2,cores=1,timeout=120,root=KIT):
        import kickmix as km
        sys.modules['circ']=km
        from leader_unfused_d79 import make
        solve,construction=make(km,mode,monic=True)
        circuits={};registers={}
        for direction in ('forward','round'):
            b=km.CircuitBuilder()
            f=[b.alloc_qubits(12) for _ in range(17)]
            g=[b.alloc_qubits(12) for _ in range(17)]
            rs=[[b.alloc_qubits(12) for _ in range(17)] for _ in range(2)]
            pad=b.alloc_qubits(25)
            phase={k:{} for k in ['a','q','heads','gap_flags','given_gap','incoming_gap','return_mask','returned_gap','held_gap']}
            phase['_short_monic']=True
            solve(b,f,g,rs,reverse=False,phase=phase)
            if direction=='round':
                solve(b,f,g,rs,reverse=True,phase=phase)
                assert b.num_allocated_qubits==841,(b.num_allocated_qubits,phase)
                assert not any(v for v in phase.values() if isinstance(v,dict)),phase
            circuits[direction]=b.finish_circuit()
            registers[direction]=km.array([q for w in f+g+rs[0]+rs[1] for q in w])
            print(direction,'Q',circuits[direction].num_qubits,'T_static',circuits[direction].operation_statistics().num_toffoli_like,flush=True)
        rng=np.random.default_rng(SEED)
        v=rng.integers(0,4096,size=(64,68),dtype=np.int64)
        v[:,33]=rng.integers(1,4096,size=64)
        wanted=v.copy();F=km.GF2Field(12)
        for i,row in enumerate(v):
            wanted[i,34:]=np.array(reference(F,list(row[:17])+[1],row[17:34],[row[34:51],row[51:68]])).ravel()
        result=dict(construction=construction,seed=SEED,shots=64,entry_live=841,
                    scope='implicit monic root component; current outer cannot use without normalization',rows=[])
        for direction,c in circuits.items():
            sim=km.Simulator(batch_size=64,debug_print=False,counting_operations=True,seed=SEED+1)
            sim.use_same_registers_as(c);sim.write_across_shots(registers[direction],bits(v));sim.do(c)
            got=words(sim.read_across_shots(registers[direction]),68)
            row=dict(mode=direction,Q=c.num_qubits,mean_T=sim.operation_statistics().num_toffoli_like/64,
                     value_failures=int(np.any(got!=(wanted if direction=='forward' else v),axis=1).sum()))
            if direction=='round':
                row.update(phase_failures=int(np.asarray(sim.read_phase_flipped_across_shots()).sum()),
                    scratch_failures=int(sim.read_across_shots(km.array([km.q(i) for i in range(816,c.num_qubits)])).any(axis=0).sum()))
            print(json.dumps(row),flush=True);result['rows'].append(row)
        result['peak_ram_gib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20
        target.write_text(json.dumps(result,indent=2)+'\n')
        assert all(not r['value_failures'] and not r.get('phase_failures',0) and not r.get('scratch_failures',0) for r in result['rows']),result

if __name__=='__main__':main()
