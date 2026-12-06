"""Explicit D80 source hook selection; inherited D79 comparator always applied."""
def install(context,mode):
    if mode in ('transpose11_shear','transpose11_scalar_leaf','transpose11_scalar_leaf_loan','transpose11_scalar_leaf_loan_borders','transpose11_scalar_leaf_loan_all','transpose11_scalar_leaf_loan_compact'):
        accounting=None
        if mode in ('transpose11_scalar_leaf_loan','transpose11_scalar_leaf_loan_borders','transpose11_scalar_leaf_loan_all','transpose11_scalar_leaf_loan_compact'):
            from pipeline_loan_accounting_d80 import install as ledger
            accounting=ledger(context)
        from wide_tensor_d79 import install as wide
        from v150_parts_d79 import install as v150
        from source_shear_d80 import install as shear
        from transpose_window_d80 import install as window
        state={'wide':wide(context,window8=False),'v150':v150(context),
               'shear':shear(context,expected_calls=6),'window':window(context)}
        if mode in ('transpose11_scalar_leaf','transpose11_scalar_leaf_loan','transpose11_scalar_leaf_loan_borders','transpose11_scalar_leaf_loan_all','transpose11_scalar_leaf_loan_compact'):
            from scalar_leaf_d80 import install as leaf
            state['scalar_leaf']=leaf(context)
        if mode in ('transpose11_scalar_leaf_loan','transpose11_scalar_leaf_loan_borders','transpose11_scalar_leaf_loan_all','transpose11_scalar_leaf_loan_compact'):
            from scalar_flag_loan_d80 import install as loan
            state['scalar_flag_loan']=loan(context)
            state['pipeline_accounting']=accounting
        if mode=='transpose11_scalar_leaf_loan_borders':
            from virtual_borders_d80 import install as borders
            state['virtual_borders']=borders(context)
        if mode=='transpose11_scalar_leaf_loan_all':
            from virtual_borders_all_d80 import install as borders
            state['virtual_borders_all']=borders(context)
        if mode=='transpose11_scalar_leaf_loan_compact':
            from virtual_borders_compact_d80 import install as borders
            state['virtual_borders_compact']=borders(context)
        context['write']('d80_hooks.json',state)
        return state
    from hooks_d79 import install as inherited
    state=inherited(context,'borders_v150_shear')
    if mode=='control_d79':
        return state
    if mode=='component_trace':
        from trace_core_d80 import run
        run(context)
        raise SystemExit(0)
    if mode=='component_transpose11':
        from check_gap_d80 import run
        run(context,'transpose11')
        raise SystemExit(0)
    if mode=='component_scalar_leaf':
        from check_gap_d80 import run
        run(context,'scalar_leaf')
        raise SystemExit(0)
    if mode=='component_combined':
        from check_gap_d80 import run
        run(context,'transpose11_scalar_leaf')
        raise SystemExit(0)
    if mode=='component_window8':
        from check_gap_d80 import run
        run(context,'transpose118_scalar_leaf')
        raise SystemExit(0)
    if mode=='component_scalar_loan':
        from check_gap_d80 import run
        run(context,'transpose11_scalar_leaf_loan')
        raise SystemExit(0)
    if mode=='component_virtual_borders':
        from check_gap_d80 import run
        run(context,'transpose11_scalar_leaf_loan_borders')
        raise SystemExit(0)
    if mode=='component_virtual_all':
        from check_gap_d80 import run
        run(context,'transpose11_scalar_leaf_loan_all')
        raise SystemExit(0)
    if mode=='component_virtual_compact':
        from check_gap_d80 import run
        run(context,'transpose11_scalar_leaf_loan_compact')
        raise SystemExit(0)
    raise ValueError('Unknown D80 mode: '+mode)
