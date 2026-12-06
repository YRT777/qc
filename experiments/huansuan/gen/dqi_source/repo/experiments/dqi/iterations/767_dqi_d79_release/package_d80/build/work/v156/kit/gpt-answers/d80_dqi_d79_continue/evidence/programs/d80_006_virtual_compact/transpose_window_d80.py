"""Extend the current five-mode transpose to explicitly named existing windows.

Unlike historical 574/636, the tensor is D68b's 000/100/010/001/101 kernel,
with D79's exact source shear. No source-debt or local-flag logic is replaced.
The original dispatcher sets and their assertions stay unchanged.
"""
import inspect,textwrap
def install(context,windows=(11,)):
    P=context['P'];W=P.NewWindow
    selected=frozenset(windows)
    assert selected in (frozenset({11}),frozenset({11,8}))
    old=W.emit
    source=textwrap.dedent(inspect.getsource(old))
    anchor='fuse_upper=n in TRANSPOSE_WINDOWS'
    assert source.count(anchor)==1 and not old.__closure__
    source=source.replace(anchor,'fuse_upper=n in TRANSPOSE_WINDOWS or n in D80_WINDOWS')
    scope=dict(old.__globals__,D80_WINDOWS=selected)
    exec(compile(source,__file__+':emit','exec'),scope)
    emit=scope['emit']
    stats={'windows':sorted(selected),'calls':[],'source':inspect.getsourcefile(old)}
    def observed(builder,A,B,rhss,inverse,previous,phase,closing):
        if len(B) in selected:
            stats['calls'].append({'n':len(B),'inverse':inverse,'closing':closing,'entry_live':builder.num_allocated_qubits})
        return emit(builder,A,B,rhss,inverse,previous,phase,closing)
    W.emit=observed
    parent=P.emit
    def checked(*a,**kw):
        result=parent(*a,**kw)
        assert len(stats['calls'])==2*len(selected),stats
        context['write']('d80_transpose_window.json',stats)
        return result
    P.emit=checked
    P.assert_bindings()
    return stats
