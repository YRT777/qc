"""Exact scalar leaf with a 120-T conditional two-head scale.

For a=A[-1], b=B[0], h=[a=0], parent heads t, parent quotient c,p:
 normal: (u,t) -> (u/(a*b),t)
 gap:    (u,t) -> (t/b,(u/b+c*t)/p).
Compute h, conditionally divide u by b, run the original local map with
UNSCALED a, then divide the resulting heads by b. Reverse these exact steps
on closing. This removes both a scalings and the unconditional initial
head scale. The replacement conditional scale costs 120 T for two heads,
versus 168 T removed in each direction. No new assumed-zero input word.

The measured temporary F*u_old equals F*inverse_multiplier*u_new. Its HMR
character is repaid with the one shared 12-bit masked inverse multiplier.
Each local/deferred inverse mask retains its actual original witness.

Credits: the lineage starting from Syed Asad Ali; Ertuğrul Özer; Areeb Ali;
the conditional paired-scale construction follows the public dqi_int_mon1 idea.
"""

def conditional_scale(b,heads,multiplier,inverse_multiplier,flag,C):
    from tower_inverse import xor_product,phase_product,kernel
    masks=[]
    for head in heads:
        t=b.alloc_qubits(12);b.init_and(flag,head,t)
        b.cx(t,head);xor_product(b,multiplier,t,head)
        mask=b.alloc_bits(12);b.hmr(t,mask);b.free(t)
        masks.append(mask)
    masked=b.alloc_qubits(12);b.init_and(flag,inverse_multiplier,masked)
    for head,mask in zip(heads,masks):
        phase_product(b,masked,head,mask,kernel(12));b.free(mask)
    b.del_and(flag,inverse_multiplier,masked);b.free(masked)

def install(context):
    C=context['P'].NewCore;old=C.scalar_slot
    stats={'calls':[],'expected_complete_calls':2,'T_saved_per_call':48}
    def local(b,A,B,rhss,previous,inverse,phase,closing,h):
        q=A[-1];heads=[r[-1] for r in rhss]
        parents,c,p,monic=previous
        assert not monic
        def cross():
            masked=b.alloc_qubits(12);b.init_and(h[0],c,masked)
            for head,parent in zip(heads,parents):C.xor_product(b,masked,parent,head)
            b.del_and(h[0],c,masked);b.free(masked)
        def exchange():
            for head,parent in zip(heads,parents):b.cswap(h[0],head,parent)
        if inverse:cross()
        else:exchange()
        b.cswap(h[0],q,p)
        if closing:
            assert not inverse
            C.paired_scale.multiply_closing(b,heads,q,phase.quotients.pop(1))
        else:
            assert inverse and 1 not in phase.quotients
            phase.quotients[1]=C.paired_scale.divide_prefix(b,heads,q)
        b.cswap(h[0],q,p)
        if inverse:exchange()
        else:cross()
    def scalar_slot(b,A,B,rhss,monic,inverse,previous,phase=None,closing=False):
        if monic or phase is None or previous is None or previous[3]:
            return old(b,A,B,rhss,monic,inverse,previous,phase,closing)
        assert len(B)==1 and len(A)==2 and len(rhss)==2
        heads=[r[0] for r in rhss];beta=B[0]
        loan=getattr(phase,'d80_leaf_flag',None)
        if loan is None:
            h=b.alloc_qubits(1);C.toggle_zero(b,A[-1],h[0])
        else:
            h,witness,used=loan
            assert witness==tuple(A[-1]) and not used
        reciprocal=C.compact_inverse_twelve(b,beta)
        C.accept_debt(b,reciprocal,1,phase,closing)
        if inverse:
            conditional_scale(b,heads,reciprocal,beta,h[0],C)
        else:
            C.scale(b,heads,beta,reciprocal,False)
        debt=C.erase_inverse_word(b,beta,reciprocal,True)
        local(b,A,B,rhss,previous,inverse,phase,closing,h)
        reciprocal=C.compact_inverse_twelve(b,beta)
        C.repay_inverse_mask(b,reciprocal,debt)
        if inverse:
            C.scale(b,heads,beta,reciprocal,True)
        else:
            conditional_scale(b,heads,beta,reciprocal,h[0],C)
        C.finish_reciprocal(b,beta,reciprocal,1,phase,closing)
        if loan is None:
            C.defer_local_flag(b,A[-1],h,1,phase,closing);b.free(h)
        else:
            phase.d80_leaf_flag=(h,tuple(A[-1]),True)
        stats['calls'].append({'inverse':inverse,'closing':closing,'exit_live':b.num_allocated_qubits,'parent_flag_loan':loan is not None})
        context['write']('d80_scalar_leaf.json',stats)
    C.scalar_slot=scalar_slot
    parent=context['P'].emit
    def checked(*args,**kw):
        result=parent(*args,**kw)
        assert len(stats['calls'])==2,stats
        return result
    context['P'].emit=checked
    return stats
