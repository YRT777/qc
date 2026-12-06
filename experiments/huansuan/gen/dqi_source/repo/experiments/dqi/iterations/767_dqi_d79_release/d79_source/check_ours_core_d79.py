"""Same Bezout component contract as the leader-base probe, on our live stack."""
from pathlib import Path
import json
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
from test_leader_core_d79 import bits, words, reference, SEED

def run(context, variant='component'):
    P,km=context['P'],context['km']
    circuit={};regs={};details=[]
    for mode in ('forward','round'):
        b=km.CircuitBuilder()
        f=[b.alloc_qubits(12) for _ in range(18)]
        g=[b.alloc_qubits(12) for _ in range(17)]
        rs=[[b.alloc_qubits(12) for _ in range(17)] for _ in range(2)]
        spare=b.alloc_qubits(25)
        w=P.NewOuter.GaugeLender(b,spare[-1])
        phase=P.NewCore.PhaseContext(w)
        phase.gauge_carrier=P.NewOuter.GaugeCarrier(w,spare[-1],spare[:12])
        phase.gauge_h_requeries=0
        P.NewCore.emit(w,f,g,rs,True,phase,False)
        fwd_live=b.num_allocated_qubits
        if mode=='round':
            P.NewCore.emit(w,f,g,rs,False,phase,True)
            assert b.num_allocated_qubits==853,b.num_allocated_qubits
            assert not phase.beta and not phase.flags and not phase.quotients
        circuit[mode]=b.finish_circuit()
        regs[mode]=km.array([q for a in f+g+rs[0]+rs[1] for q in a])
        print(mode,'Q',circuit[mode].num_qubits,'T_static',circuit[mode].operation_statistics().num_toffoli_like,'forward_live',fwd_live,flush=True)
    rng=np.random.default_rng(SEED)
    values=rng.integers(0,4096,size=(64,69),dtype=np.int64)
    values[:,17]=rng.integers(1,4096,size=64)
    values[:,34]=rng.integers(1,4096,size=64)
    expected=values.copy();F=km.GF2Field(12)
    for i,v in enumerate(values):
        expected[i,35:]=np.array(reference(F,v[:18],v[18:35],[v[35:52],v[52:69]])).ravel()
    result=dict(seed=SEED,shots=64,entry_live=853,scope='our current580 core with named component variant',variant=variant,rows=[])
    for mode,c in circuit.items():
        sim=km.Simulator(batch_size=64,debug_print=False,counting_operations=True,seed=SEED+1)
        sim.use_same_registers_as(c);sim.write_across_shots(regs[mode],bits(values));sim.do(c)
        got=words(sim.read_across_shots(regs[mode]),69)
        row=dict(mode=mode,Q=c.num_qubits,value_failures=int(np.any(got!=(expected if mode=='forward' else values),axis=1).sum()),mean_T=sim.operation_statistics().num_toffoli_like/64)
        if mode=='round':
            row['phase_failures']=int(np.asarray(sim.read_phase_flipped_across_shots()).sum())
            row['scratch_failures']=int(sim.read_across_shots(km.array([km.q(i) for i in range(828,c.num_qubits)])).any(axis=0).sum())
        result['rows'].append(row);print(json.dumps(row),flush=True)
    (HERE/'evidence'/('ours_core_'+variant+'.json')).write_text(json.dumps(result,indent=2)+'\n')
    assert all(r['value_failures']==0 and not r.get('phase_failures',0) and not r.get('scratch_failures',0) for r in result['rows']),result
