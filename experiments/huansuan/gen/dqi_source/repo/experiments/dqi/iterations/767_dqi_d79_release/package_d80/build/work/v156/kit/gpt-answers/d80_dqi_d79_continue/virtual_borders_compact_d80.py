"""Charge a three-column shared tensor on the virtual border's points 0,1,2.

At point p, the exact effective coefficient is (1+g*(p+1))*C[p].
Point 1 needs no mask; two 12-bit AND masks cover points 0 and 2.
The rank224 tensor replaces252 T and the masks cost24: net4 T/border.
The remaining points use masked coefficient pairs or a singleton. This
removes the original two head-mask/moment costs (24 T) per border. Complete
border savings at coefficient lengths4,5,6,7 are16,18,8,8 T respectively in this compact-tail version.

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
    stats={'borders':[],'frames':[],'T_saved_per_border':{4:16,5:18,6:8,7:8}}
    def masks(b,coeff,g,points,undo=None):
        if undo is None:
            words=[]
            for point in points:
                m=b.alloc_qubits(12);b.init_and(g,coeff[point],m)
                V.add_scaled(b,m,coeff[point],point^1);words.append(m)
            return words
        for point,m in reversed(list(zip(points,undo))):
            V.add_scaled(b,m,coeff[point],point^1)
            b.del_and(g,coeff[point],m);b.free(m)
    def supported(b,coeff,rhss):
        return len(coeff)>=3 and len(rhss)==2 and all(len(r)==len(coeff)+1 for r in rhss) and b.num_free_qubits>=24 and distinct([*coeff,*(w for r in rhss for w in r)])
    # For nonzero p, the masked constant scale is invertible. Its mask can
    # be retired immediately using g*p^-1*C_new, freeing twelve helpers.
    identity_cases=0
    for p in (3,V.F.invert(3)):
        for g in (0,1):
            for a in range(4096):
                masked=a if g else 0
                changed=a^V.F.mul(p^1,masked)
                payer=V.F.mul(V.F.invert(p),changed) if g else 0
                assert payer==masked
                restored=changed^V.F.mul(V.F.invert(p)^1,changed if g else 0)
                assert restored==a
                identity_cases+=1
    stats['transient_mask_identity_cases']=identity_cases
    def controlled_constant(b,word,g,p):
        assert p
        mask=b.alloc_qubits(12);b.init_and(g,word,mask)
        V.add_scaled(b,mask,word,p^1)
        V.apply_inplace_linear(b,word,V.rows_from_columns(V.constant_columns(V.F.invert(p))))
        b.del_and(g,word,mask)
        V.apply_inplace_linear(b,word,V.rows_from_columns(V.constant_columns(p)))
        b.free(mask)
    def groups(n):
        yield [0,1,2]
        if n==6:
            yield [3,4,5]
        else:
            for j in range(3,n,2):yield list(range(j,min(j+2,n)))
    def emit_border(b,coeff,rhss,g,transpose):
        fallback=old_upper if transpose else old_lower
        if not supported(b,coeff,rhss):return fallback(b,coeff,rhss,g)
        entry=b.num_allocated_qubits;n=len(coeff);V.evaluate_low(b,coeff)
        for rhs in rhss:
            if transpose:V.apply_inplace_linear(b,V.flat(rhs[:-1]),V.dual_evaluation_rows(n))
            else:V.evaluate_low(b,rhs[:-1])
        charged=0
        for group in groups(n):
            transient=3 if group==[3,4,5] else None
            if transient is not None:
                controlled_constant(b,coeff[transient],g,transient)
                charged+=12
            points=[j for j in group if j!=1 and j!=transient]
            assert len(points)<=2
            kept=masks(b,coeff,g,points)
            charged+=12*len(points)
            if len(group)==1:
                j=group[0]
                for rhs in rhss:
                    V.xor_product(b,coeff[j],rhs[j] if transpose else rhs[-1],rhs[-1] if transpose else rhs[j])
                charged+=84
            elif transpose:
                assert Dot.fused_dots(b,[coeff[j] for j in group],[[r[j] for j in group]+[r[-1]] for r in rhss],len(group))
                charged+=Dot.COUNT[len(group)][0]
            else:
                saved=Product.fuse(b,[r[-1] for r in rhss],[coeff[j] for j in group],[[r[j] for j in group] for r in rhss])
                assert saved==(28 if len(group)==3 else 14)
                charged+=84*len(group)-saved
            masks(b,coeff,g,points,kept)
            if transient is not None:
                controlled_constant(b,coeff[transient],g,V.F.invert(transient))
                charged+=12
        for rhs in rhss:
            if transpose:V.apply_inplace_linear(b,V.flat(rhs[:-1]),V.dual_evaluation_rows(n,True))
            else:V.evaluate_low(b,rhs[:-1],True)
        V.evaluate_low(b,coeff,True)
        saving=84*n+24-charged
        assert saving=={4:16,5:18,6:8,7:8}[n]
        stats['borders'].append(dict(kind='upper' if transpose else 'lower',n=n,entry_live=entry,raw_T_saved=saving))
    def lower(b,coeff,rhss,g):return emit_border(b,coeff,rhss,g,False)
    def upper(b,coeff,rhss,g):return emit_border(b,coeff,rhss,g,True)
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
        assert sum(r['raw_T_saved'] for r in stats['borders'])==200,stats
        context['write']('d80_virtual_borders_compact.json',stats)
        return result
    P.emit=checked
    return stats
