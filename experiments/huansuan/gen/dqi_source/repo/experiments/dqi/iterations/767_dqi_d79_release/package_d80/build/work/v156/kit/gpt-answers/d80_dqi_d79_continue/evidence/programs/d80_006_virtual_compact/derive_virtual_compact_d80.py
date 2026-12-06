"""Derive a charged six-coefficient tail using one transient coefficient mask."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
s=(HERE/'virtual_borders_all_d80.py').read_text()
s=s.replace('{4:16,5:18,6:6,7:8}','{4:16,5:18,6:8,7:8}')
s=s.replace('are16,18,6,8 T respectively.','are16,18,8,8 T respectively in this compact-tail version.')
anchor='    def groups(n):\n        yield [0,1,2]\n        for j in range(3,n,2):yield list(range(j,min(j+2,n)))'
assert s.count(anchor)==1
s=s.replace(anchor,'''    # For nonzero p, the masked constant scale is invertible. Its mask can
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
            for j in range(3,n,2):yield list(range(j,min(j+2,n)))''')
anchor='            points=[j for j in group if j!=1]\n            assert len(points)<=2'
assert s.count(anchor)==1
s=s.replace(anchor,'''            transient=3 if group==[3,4,5] else None
            if transient is not None:
                controlled_constant(b,coeff[transient],g,transient)
                charged+=12
            points=[j for j in group if j!=1 and j!=transient]
            assert len(points)<=2''')
anchor='            masks(b,coeff,g,points,kept)'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'''
            if transient is not None:
                controlled_constant(b,coeff[transient],g,V.F.invert(transient))
                charged+=12''')
s=s.replace("==192,stats","==200,stats")
s=s.replace("'d80_virtual_borders_all.json'","'d80_virtual_borders_compact.json'")
(HERE/'virtual_borders_compact_d80.py').write_text(s)
