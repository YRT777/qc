"""Explicit source hook selection for D79 trials."""
def install(context, mode):
    if mode == 'borders_v150_shear':
        from wide_tensor_d79 import install as install_wide
        from v150_parts_d79 import install as install_v150_parts
        from source_shear_d79 import install as install_shear
        result={'wide':install_wide(context,window8=False),'v150_parts':install_v150_parts(context),
                'source_shear':install_shear(context)}
        context['write']('d79_hooks.json',result)
        return result
    if mode == 'component_gaps':
        from check_gap_core_d79 import run
        run(context)
        raise SystemExit(0)
    if mode == 'wide_v150_shear':
        from wide_tensor_d79 import install as install_wide
        from v150_parts_d79 import install as install_v150_parts
        from source_shear_d79 import install as install_shear
        result={'wide':install_wide(context),'v150_parts':install_v150_parts(context),
                'source_shear':install_shear(context)}
        context['write']('d79_hooks.json',result)
        return result
    if mode == 'wide_v150_parts':
        from wide_tensor_d79 import install as install_wide
        from v150_parts_d79 import install as install_v150_parts
        result={'wide':install_wide(context),'v150_parts':install_v150_parts(context)}
        context['write']('d79_hooks.json',result)
        return result
    if mode == 'component_wide':
        from wide_tensor_d79 import install as install_wide
        install_wide(context)
        from check_ours_core_d79 import run
        run(context, 'wide')
        raise SystemExit(0)
    if mode == 'component_ours':
        from check_ours_core_d79 import run
        run(context)
        raise SystemExit(0)
    if mode == 'tensor_borders580':
        from tensor_borders_d79 import install as install_borders
        result = install_borders(context)
        context['write']('d79_hooks.json', result)
        return result
    if mode == 'wide_tensor_window8':
        from wide_tensor_d79 import install as install_wide
        result=install_wide(context)
        context['write']('d79_hooks.json',result)
        return result
    raise ValueError('Unknown D79 hook mode: ' + mode)
