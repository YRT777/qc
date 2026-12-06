"""Exact full-pipeline accounting for 30 measured debts plus two flag handoffs.

Reconstruct the retained D67 entry point and require its bytecode/constants to
match before changing the single obsolete count. Every other assertion and
all quantum generator operations remain identical.
"""
import ast
from pathlib import Path

def install(context):
    P=context['P'];old=P.emit
    assert not old.__closure__ and '_dqi580_d67_state' in old.__globals__
    text=Path(P.__file__).read_text();tree=ast.parse(text)
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='emit')
    source='\n'.join(text.splitlines()[node.lineno-1:node.end_lineno])+'\n'
    for before,after in {
        'assert outer.core.gauge_h_requeries == 1':'assert outer.core.gauge_h_requeries == 0',
        'assert carrier.parked_phase_payments == 2':"assert _dqi580_d67_state['stats']['ordinary_phase_payments'] == 2",
    }.items():
        assert source.count(before)==1
        source=source.replace(before,after)
    scope=dict(old.__globals__);exec(compile(source,__file__+':baseline','exec'),scope)
    baseline=scope['emit']
    assert baseline.__code__.co_code==old.__code__.co_code
    assert baseline.__code__.co_consts==old.__code__.co_consts
    assert baseline.__code__.co_names==old.__code__.co_names
    before='    assert len(outer.core.local_created) == len(outer.core.local_retired) == 32'
    after="""    assert len(outer.core.local_created) == len(outer.core.local_retired) == 30
    expected_local={(closing,n) for closing in (False,True) for n in range(3,18)}
    assert set(outer.core.local_created)==set(outer.core.local_retired)==expected_local
    assert outer.core.d80_leaf_handoffs==[(False,2),(True,2)]
    assert not hasattr(outer.core,'d80_leaf_flag')"""
    assert source.count(before)==1
    source=source.replace(before,after)
    scope=dict(old.__globals__);exec(compile(source,__file__+':loan','exec'),scope)
    P.emit=scope['emit']
    ledger=context['piece_states']['d67']['whole_pipeline_assertions']
    assert ledger.pop('local_flags_unchanged')==32
    ledger.update(physical_local_debts=30,consumed_quantum_handoffs=2,
                  quantum_operations_changed_by_assertion_patch=0)
    result=dict(physical_local_debts=30,quantum_handoffs=[[False,2],[True,2]],
                original_entry_point_bytecode_verified=True,quantum_operations_changed=0)
    context['write']('d80_pipeline_loan_accounting.json',result)
    return result
