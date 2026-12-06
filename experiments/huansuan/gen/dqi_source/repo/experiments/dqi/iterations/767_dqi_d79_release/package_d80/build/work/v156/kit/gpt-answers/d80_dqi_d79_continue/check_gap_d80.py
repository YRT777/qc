"""Matched D79-versus-D80 forced-gap values and full return phase/scratch check."""
import json,resource
import numpy as np
from check_gap_core_d79 import fixtures
from test_leader_core_d79 import SEED,bits,words,reference

def run(context,change):
    P,km=context['P'],context['km']
    F=km.GF2Field(12);values,labels=fixtures(F);shots=len(values)
    context['write']('gap_inputs.json',dict(seed=SEED,coin_seed=SEED+1,labels=labels,values=values.tolist()))
    wanted=values.copy()
    for i,v in enumerate(values):
        wanted[i,35:]=np.array(reference(F,v[:18],v[18:35],[v[35:52],v[52:69]])).ravel()
    result={'seed':SEED,'coin_seed':SEED+1,'shots':shots,'entry_live':865,'rows':[],'change':change}
    for variant in ('d79_control',change):
        if variant==change:
            if change=='transpose11':
                from transpose_window_d80 import install
                install(context)
            elif change=='scalar_leaf':
                from scalar_leaf_d80 import install
                install(context)
            elif change=='transpose11_scalar_leaf':
                from transpose_window_d80 import install as window
                from scalar_leaf_d80 import install as leaf
                window(context)
                leaf(context)
            elif change=='transpose118_scalar_leaf':
                from transpose_window_d80 import install as window
                from scalar_leaf_d80 import install as leaf
                from window8_d80 import install as window8
                window(context,windows=(11,8))
                leaf(context)
                window8(context)
            elif change in ('transpose11_scalar_leaf_loan','transpose11_scalar_leaf_loan_borders','transpose11_scalar_leaf_loan_all','transpose11_scalar_leaf_loan_compact'):
                from transpose_window_d80 import install as window
                from scalar_leaf_d80 import install as leaf
                from scalar_flag_loan_d80 import install as loan
                window(context)
                leaf(context)
                loan(context)
                if change=='transpose11_scalar_leaf_loan_borders':
                    from virtual_borders_d80 import install as borders
                    borders(context)
                if change=='transpose11_scalar_leaf_loan_all':
                    from virtual_borders_all_d80 import install as borders
                    borders(context)
                if change=='transpose11_scalar_leaf_loan_compact':
                    from virtual_borders_compact_d80 import install as borders
                    borders(context)
            else:raise ValueError(change)
        for mode in ('forward','round'):
            b=km.CircuitBuilder();b.set_max_qubits(890)
            f=[b.alloc_qubits(12) for _ in range(18)];g=[b.alloc_qubits(12) for _ in range(17)]
            rs=[[b.alloc_qubits(12) for _ in range(17)] for _ in range(2)];pad=b.alloc_qubits(37)
            w=P.NewOuter.GaugeLender(b,pad[-1]);phase=P.NewCore.PhaseContext(w)
            phase.gauge_carrier=P.NewOuter.GaugeCarrier(w,pad[-1],pad[:12]);phase.gauge_h_requeries=0
            P.NewCore.emit(w,f,g,rs,True,phase,False)
            if mode=='round':
                P.NewCore.emit(w,f,g,rs,False,phase,True)
                assert b.num_allocated_qubits==865
                assert not phase.beta and not phase.flags and not phase.quotients
                if hasattr(phase,'local_flags'):assert not phase.local_flags
            c=b.finish_circuit();del b,w,phase
            reg=km.array([q for a in f+g+rs[0]+rs[1] for q in a])
            sim=km.Simulator(batch_size=shots,debug_print=False,counting_operations=True,seed=SEED+1)
            sim.use_same_registers_as(c);sim.write_across_shots(reg,bits(values));sim.do(c)
            got=words(sim.read_across_shots(reg),69)
            fail=np.any(got!=(wanted if mode=='forward' else values),axis=1)
            row=dict(variant=variant,mode=mode,Q=c.num_qubits,static_T=c.operation_statistics().num_toffoli_like,
                     mean_T=sim.operation_statistics().num_toffoli_like/shots,value_failures=int(fail.sum()),
                     failed_value_cases=[labels[i] for i in np.flatnonzero(fail)])
            if mode=='round':
                ph=np.asarray(sim.read_phase_flipped_across_shots())
                scratch=sim.read_across_shots(km.array([km.q(i) for i in range(828,c.num_qubits)])).any(axis=0)
                row.update(phase_failures=int(ph.sum()),scratch_failures=int(scratch.sum()),
                           failed_phase_cases=[labels[i] for i in np.flatnonzero(ph)],
                           failed_scratch_cases=[labels[i] for i in np.flatnonzero(scratch)])
            result['rows'].append(row);context['write']('gap_result.json',result)
            print(json.dumps(row),flush=True)
            del sim,c
    result['peak_ram_gib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20
    context['write']('gap_result.json',result)
    assert all(not r['value_failures'] and not r.get('phase_failures',0) and not r.get('scratch_failures',0) for r in result['rows']),result
