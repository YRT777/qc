"""Charge a three-column shared tensor on the virtual border's points 0,1,2.

At point p, the exact effective coefficient is (1+g*(p+1))*C[p].
Point 1 needs no mask; two 12-bit AND masks cover points 0 and 2.
The rank224 tensor replaces252 T and the masks cost24: net4 T/border.
The remaining points retain the original measured-moment implementation.

The generic frame's source arithmetic only changes A and restores B. Borders
only change RHS and restore B. Commute these complete operations so the beta
reciprocal is absent during the border. This exposes24 helpers at Q890 with
the same zero flag, source, quotient, and measurement-debt interfaces.
"""
import ast
from pathlib import Path
from tensor_borders_d79 import Product,Dot,distinct

def install(context):
    P=context['P'];C=P.NewCore;V=C.virtual
    old_lower,old_upper=V.lower,V.upper
    stats={'borders':[],'frames':[],'T_saved_per_border':4}
    def masks(b,coeff,g,undo=None):
        if undo is None:
            words=[]
            for point in (0,2):
                m=b.alloc_qubits(12);b.init_and(g,coeff[point],m)
                V.add_scaled(b,m,coeff[point],point^1);words.append(m)
            return words
        for point,m in reversed(list(zip((0,2),undo))):
            V.add_scaled(b,m,coeff[point],point^1)
            b.del_and(g,coeff[point],m);b.free(m)
    def supported(b,coeff,rhss):
        return len(coeff)>=3 and len(rhss)==2 and all(len(r)==len(coeff)+1 for r in rhss) and b.num_free_qubits>=24 and distinct([*coeff,*(w for r in rhss for w in r)])
    def lower(b,coeff,rhss,g):
        if not supported(b,coeff,rhss):return old_lower(b,coeff,rhss,g)
        entry=b.num_allocated_qubits;V.evaluate_low(b,coeff)
        for rhs in rhss:V.evaluate_low(b,rhs[:-1])
        kept=masks(b,coeff,g)
        assert Product.fuse(b,[r[-1] for r in rhss],coeff[:3],[r[:3] for r in rhss])==28
        masks(b,coeff,g,kept)
        for rhs in rhss:
            h=rhs[-1];low=rhs[:-1]
            masked=b.alloc_qubits(12);b.init_and(g,h,masked)
            for point in range(3,len(coeff)):
                V.add_scaled(b,masked,h,point^1)
                V.xor_product(b,coeff[point],h,low[point])
                V.add_scaled(b,masked,h,point^1)
            b.del_and(g,h,masked);b.free(masked)
            V.evaluate_low(b,low,True)
        V.evaluate_low(b,coeff,True)
        stats['borders'].append(dict(kind='lower',n=len(coeff),entry_live=entry,raw_T_saved=4))
    def upper(b,coeff,rhss,g):
        if not supported(b,coeff,rhss):return old_upper(b,coeff,rhss,g)
        entry=b.num_allocated_qubits;V.evaluate_low(b,coeff)
        for rhs in rhss:V.apply_inplace_linear(b,V.flat(rhs[:-1]),V.dual_evaluation_rows(len(coeff)))
        kept=masks(b,coeff,g)
        assert Dot.fused_dots(b,coeff[:3],[r[:3]+[r[-1]] for r in rhss],3)
        masks(b,coeff,g,kept)
        for rhs in rhss:
            h=rhs[-1];low=rhs[:-1];moment=b.alloc_qubits(12)
            for point in range(3,len(coeff)):
                V.add_scaled(b,h,moment,point^1)
                V.xor_product(b,coeff[point],low[point],h)
                V.add_scaled(b,h,moment,point^1)
            b.ccx(g,moment,h)
            mask=b.alloc_bits(12);b.hmr(moment,mask);b.free(moment)
            for point in range(3,len(coeff)):
                factor=point^1
                V.apply_inplace_linear(b,coeff[point],V.rows_from_columns(V.constant_columns(factor)))
                V.phase_product(b,coeff[point],low[point],mask,V.kernel(12))
                V.apply_inplace_linear(b,coeff[point],V.rows_from_columns(V.constant_columns(V.F.invert(factor))))
            b.free(mask)
            V.apply_inplace_linear(b,V.flat(low),V.dual_evaluation_rows(len(low),True))
        V.evaluate_low(b,coeff,True)
        stats['borders'].append(dict(kind='upper',n=len(coeff),entry_live=entry,raw_T_saved=4))
    V.lower,V.upper=lower,upper
    text=Path(C.__file__).read_text();tree=ast.parse(text)
    node=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='frame')
    source='\n'.join(text.splitlines()[node.lineno-1:node.end_lineno])+'\n'
    replacements={
        '    if inverse:lower()\n    else:upper()\n    if use_virtual:':
        '    if not use_virtual:\n        if inverse:lower()\n        else:upper()\n    if use_virtual:',
        '    # A local paired reciprocal needs 24 arithmetic bits.':
        '    if use_virtual:\n        if inverse:lower()\n        else:upper()\n    # A local paired reciprocal needs 24 arithmetic bits.',
        '    if use_virtual:\n        reciprocal=virtual.source_reverse(builder,A,B,flag[0])':
        '    if use_virtual:\n        if inverse:upper()\n        else:lower()\n        reciprocal=virtual.source_reverse(builder,A,B,flag[0])',
        '    if inverse:upper()\n    else:lower()\n    scale(builder,heads,beta,reciprocal,inverse)':
        '    if not use_virtual:\n        if inverse:upper()\n        else:lower()\n    scale(builder,heads,beta,reciprocal,inverse)',
    }
    for before,after in replacements.items():
        assert source.count(before)==1,before
        source=source.replace(before,after)
    scope=dict(C.__dict__);exec(compile(source,__file__+':frame','exec'),scope)
    emitted=scope['frame'];old_frame=C.frame
    def frame(builder,A,B,rhss,monic,inverse,previous=None,context=None,closing=False):
        if len(B) in (5,6,7,8) and not monic and context is not None:
            stats['frames'].append(dict(n=len(B),inverse=inverse,closing=closing))
            return emitted(builder,A,B,rhss,monic,inverse,previous,context,closing)
        return old_frame(builder,A,B,rhss,monic,inverse,previous,context,closing)
    scope['frame']=frame;C.frame=frame
    parent=P.emit
    def checked(*a,**kw):
        result=parent(*a,**kw)
        assert len(stats['frames'])==8 and len(stats['borders'])==16,stats
        context['write']('d80_virtual_borders.json',stats)
        return result
    P.emit=checked
    return stats
