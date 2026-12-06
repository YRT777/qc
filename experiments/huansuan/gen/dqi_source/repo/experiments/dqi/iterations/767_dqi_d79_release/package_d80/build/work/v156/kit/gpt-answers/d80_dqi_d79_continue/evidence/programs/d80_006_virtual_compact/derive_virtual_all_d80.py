"""Derive the all-column version while preserving the tested triplet version."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
s=(HERE/'virtual_borders_d80.py').read_text()
s=s.replace('The remaining points retain the original measured-moment implementation.',
'''The remaining points use masked coefficient pairs or a singleton. This
removes the original two head-mask/moment costs (24 T) per border. Complete
border savings at coefficient lengths4,5,6,7 are16,18,6,8 T respectively.''')
s=s.replace("'T_saved_per_border':4", "'T_saved_per_border':{4:16,5:18,6:6,7:8}")
s=s.replace('def masks(b,coeff,g,undo=None):','def masks(b,coeff,g,points,undo=None):')
s=s.replace('for point in (0,2):','for point in points:')
s=s.replace('zip((0,2),undo)','zip(points,undo)')
start=s.index('    def lower(');end=s.index('    V.lower,V.upper=lower,upper',start)
s=s[:start]+'''    def groups(n):
        yield [0,1,2]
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
            points=[j for j in group if j!=1]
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
        for rhs in rhss:
            if transpose:V.apply_inplace_linear(b,V.flat(rhs[:-1]),V.dual_evaluation_rows(n,True))
            else:V.evaluate_low(b,rhs[:-1],True)
        V.evaluate_low(b,coeff,True)
        saving=84*n+24-charged
        assert saving=={4:16,5:18,6:6,7:8}[n]
        stats['borders'].append(dict(kind='upper' if transpose else 'lower',n=n,entry_live=entry,raw_T_saved=saving))
    def lower(b,coeff,rhss,g):return emit_border(b,coeff,rhss,g,False)
    def upper(b,coeff,rhss,g):return emit_border(b,coeff,rhss,g,True)
'''+s[end:]
s=s.replace("context['write']('d80_virtual_borders.json',stats)","assert sum(r['raw_T_saved'] for r in stats['borders'])==192,stats\n        context['write']('d80_virtual_borders_all.json',stats)")
(HERE/'virtual_borders_all_d80.py').write_text(s)
