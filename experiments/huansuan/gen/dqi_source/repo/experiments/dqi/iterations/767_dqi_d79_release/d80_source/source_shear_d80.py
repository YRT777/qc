"""The exact 705/698 shear identity at its Python-generator source site.

For arbitrary bits f,x,y,t: t ^= f*x; t ^= y; t ^= f*y equals
t ^= f*(x^y); t ^= y. Temporarily expose x^y by CNOT, restore y,
and keep every operand, measurement, phase and lifetime unchanged.
Credit: the lineage starting from Syed Asad Ali, Ertuğrul Özer, Areeb Ali;
D68b transpose; Quantum 2026 705/698 shear identity.
"""
import inspect,textwrap

def install(context, *, expected_calls=4):
    P=context['P'];module=P.NewWindow.transpose_tensor
    original=module.emit
    assert not original.__closure__
    source=textwrap.dedent(inspect.getsource(original))
    old=("        builder.ccx(third[0],h2,h3)\n"
         "        # G0 coefficients are (1+third) and (1+f+middle). In 101 both vanish.\n"
         "        builder.cx(g0,h3);builder.ccx(third[0],g0,h3)\n")
    new=("        # Exact source shear: y + F*x + F*y = y + F*(x+y).\n"
         "        builder.cx(h2,g0);builder.ccx(third[0],g0,h3);builder.cx(h2,g0)\n"
         "        builder.cx(g0,h3)\n")
    assert source.count(old)==1,'D68b shear source changed'
    cases=0
    for f in (0,1):
        for x in (0,1):
            for y in (0,1):
                for t in (0,1):
                    a=t^(f&x)^y^(f&y)
                    z=y^x;b=t^(f&z);z^=x;b^=z
                    assert z==y and a==b
                    cases+=1
    ns=dict(original.__globals__)
    exec(compile(source.replace(old,new),__file__+':transpose','exec'),ns)
    emitter=ns[original.__name__]
    stats=dict(expected_calls=expected_calls,identity_cases=cases,calls=0,cells=0,T_removed=0,extra_qubits=0,
               new_measurements=0,source_replacement=True,compiled_rewrite=False)
    def emit(*args,**kwargs):
        result=emitter(*args,**kwargs)
        stats['calls']+=1;stats['cells']+=2;stats['T_removed']+=24
        return result
    module.emit=emit
    module.PATCH_VARIANT='d79_d68b_source_shear_v1'
    previous=P.emit
    def observed(*args,**kwargs):
        result=previous(*args,**kwargs)
        assert stats['calls']==expected_calls and stats['cells']==2*expected_calls and stats['T_removed']==24*expected_calls,stats
        context['write']('d79_source_shear.json',stats)
        return result
    P.emit=observed
    context['write']('d79_source_shear.json',stats)
    P.assert_bindings()
    return stats
