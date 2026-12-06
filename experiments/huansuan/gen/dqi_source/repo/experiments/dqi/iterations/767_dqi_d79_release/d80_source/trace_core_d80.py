"""Inspect the actual inherited converter calls, widths and static component bills."""
import inspect,json,resource
def run(context):
    P,km=context['P'],context['km']
    result={'modules':{},'calls':[]}
    for name in ('NewCore','NewOuter','NewWindow'):
        m=getattr(P,name);result['modules'][name]={'path':m.__file__}
    for label,owner,names in [('core',P.NewCore,['frame','local']),('virtual',P.NewCore.virtual,['lower','upper','products']),('window',P.NewWindow,['emit'])]:
        for name in names:
            old=getattr(owner,name)
            result['modules'][label+'.'+name]={'file':inspect.getsourcefile(old),'source':inspect.getsource(old)}
            def wrap(*args,_old=old,_label=label+'.'+name,**kw):
                b=args[0];row={'call':_label,'entry_live':b.num_allocated_qubits,'sizes':[len(x) if isinstance(x,(list,tuple)) else str(x) for x in args[1:5]]}
                result['calls'].append(row)
                out=_old(*args,**kw);row['exit_live']=b.num_allocated_qubits;return out
            setattr(owner,name,wrap)
    b=km.CircuitBuilder();b.set_max_qubits(890)
    f=[b.alloc_qubits(12) for _ in range(18)];g=[b.alloc_qubits(12) for _ in range(17)]
    rs=[[b.alloc_qubits(12) for _ in range(17)] for _ in range(2)];pad=b.alloc_qubits(37)
    w=P.NewOuter.GaugeLender(b,pad[-1]);phase=P.NewCore.PhaseContext(w)
    phase.gauge_carrier=P.NewOuter.GaugeCarrier(w,pad[-1],pad[:12]);phase.gauge_h_requeries=0
    P.NewCore.emit(w,f,g,rs,True,phase,False);P.NewCore.emit(w,f,g,rs,False,phase,True)
    assert b.num_allocated_qubits==865
    c=b.finish_circuit()
    result.update(Q=c.num_qubits,T_static=c.operation_statistics().num_toffoli_like,peak_ram_gib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20)
    context['write']('d80_core_trace.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='modules'},indent=2),flush=True)
