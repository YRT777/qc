"""Keep the parent's exact zero(B[-1]) flag through the scalar child.

At frame 2 the scalar child's A[-1] is exactly this unchanged B[-1]. The
new scalar leaf uses only this one predicate. Its 24 arithmetic helpers plus
the loaned bit still fit the existing 25-wire allowance. Keep the bit instead
of HMR/requery at either boundary; no mask or predicate is silently dropped.
"""
import ast
from pathlib import Path

def install(context):
    P=context['P'];C=P.NewCore;old=C.frame
    text=Path(C.__file__).read_text();module=ast.parse(text)
    node=next(x for x in module.body if isinstance(x,ast.FunctionDef) and x.name=='frame')
    source='\n'.join(text.splitlines()[node.lineno-1:node.end_lineno])+'\n'
    before="""    flag_debt=builder.alloc_bits(1);builder.hmr(flag,flag_debt);builder.free(flag)
    frame(builder,B,low,[r[:-1] for r in rhss],False,inverse,quotient,context,closing)
    flag=builder.alloc_qubits(1);toggle_zero(builder,B[-1],flag[0])
    pay_local_flag(builder,B[-1],flag,n,context,closing)
    builder.cz(flag_debt,flag);builder.free(flag_debt)
"""
    after="""    assert n==2 and context is not None and not monic
    assert not hasattr(context,'d80_leaf_flag')
    context.d80_leaf_flag=(flag,tuple(B[-1]),False)
    frame(builder,B,low,[r[:-1] for r in rhss],False,inverse,quotient,context,closing)
    returned,witness,used=context.d80_leaf_flag
    assert used and tuple(returned)==tuple(flag) and witness==tuple(B[-1])
    del context.d80_leaf_flag
    context.d80_leaf_handoffs.append((bool(closing),2))
    assert n not in context.local_flags
    pay_local_flag(builder,B[-1],flag,n,context,closing)
"""
    assert source.count(before)==1
    source=source.replace(before,after)
    scope=dict(C.__dict__);exec(compile(source,__file__+':frame2','exec'),scope)
    frame2=scope['frame'];stats={'calls':[],'T_saved_per_direction':22}
    def frame(builder,A,B,rhss,monic,inverse,previous=None,context=None,closing=False):
        if len(B)==2 and not monic and context is not None:
            stats['calls'].append(dict(inverse=inverse,closing=closing,entry_live=builder.num_allocated_qubits))
            return frame2(builder,A,B,rhss,monic,inverse,previous,context,closing)
        return old(builder,A,B,rhss,monic,inverse,previous,context,closing)
    C.frame=frame
    # A physical debt is removed, so require exactly the 15 remaining debts
    # and one separately recorded, consumed quantum handoff in each direction.
    node=next(x for x in module.body if isinstance(x,ast.FunctionDef) and x.name=='emit')
    source='\n'.join(text.splitlines()[node.lineno-1:node.end_lineno])+'\n'
    anchor='    before_created=len(context.local_created);before_retired=len(context.local_retired)'
    assert source.count(anchor)==1
    source=source.replace(anchor,anchor+"\n    if not hasattr(context,'d80_leaf_handoffs'):context.d80_leaf_handoffs=[]\n    before_handoffs=len(context.d80_leaf_handoffs)")
    anchor='    expected={(bool(closing),n) for n in range(2,18)}'
    assert source.count(anchor)==1
    source=source.replace(anchor,'    expected={(bool(closing),n) for n in range(3,18)}')
    anchor='    assert len(created)==len(retired)==16 and set(created)==set(retired)==expected'
    assert source.count(anchor)==1
    source=source.replace(anchor,'    assert len(created)==len(retired)==15 and set(created)==set(retired)==expected\n    assert context.d80_leaf_handoffs[before_handoffs:]==[(bool(closing),2)]\n    assert not hasattr(context,\'d80_leaf_flag\')')
    scope=dict(C.__dict__);exec(compile(source,__file__+':emit','exec'),scope)
    C.emit=scope['emit']
    parent=P.emit
    def checked(*a,**kw):
        result=parent(*a,**kw)
        assert len(stats['calls'])==2,stats
        context['write']('d80_scalar_flag_loan.json',stats)
        return result
    P.emit=checked
    return stats
