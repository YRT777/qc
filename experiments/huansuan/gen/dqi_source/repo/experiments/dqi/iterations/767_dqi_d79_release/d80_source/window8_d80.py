"""Add the charged frame-8 forward AND current five-mode transpose window."""
def install(context):
    P=context['P'];old=P.NewCore.frame
    stats={'calls':[]}
    def frame(builder,A,B,rhss,monic,inverse,previous=None,context=None,closing=False):
        if not monic and context is not None and len(B)==8:
            stats['calls'].append(dict(inverse=inverse,closing=closing,entry_live=builder.num_allocated_qubits))
            return P.NewWindow.emit(builder,A,B,rhss,inverse,previous,context,closing)
        return old(builder,A,B,rhss,monic,inverse,previous,context,closing)
    P.NewCore.frame=frame
    parent=P.emit
    def checked(*a,**kw):
        result=parent(*a,**kw)
        assert len(stats['calls'])==2,stats
        context['write']('d80_window8.json',stats)
        return result
    P.emit=checked
    return stats
