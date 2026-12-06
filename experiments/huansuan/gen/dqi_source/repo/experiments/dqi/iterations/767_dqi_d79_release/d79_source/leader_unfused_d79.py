"""Own explicit reconstruction from the released Atakan base, not kv_unfused5.

Skip its three-level payload fusions so the released ThemBones two-level
forward/reverse payload installers can own those interfaces. All coefficients
and phase contracts are tested against an independent Bezout reference.
"""
import os
import sys
import types
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE/'inputs/atakan_base/datasets/qcc-dqi-nonempty-projective-lean-source-v3/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source'
TOOLS=HERE/'inputs/leader/gen/dqi/tools'

def make(km, mode, *, monic=False):
    import selected as s
    p=s.p
    cv=p.install_dot_cache(p.install_base_zero(p.install_undo_zeros(
        p.install_child_inverse(p.install_retained_gaps(p.make_converter())))))
    cv=s.hankel_cache_even.install(cv)
    cv=s.joint_cached.install(cv,root_sources=18)
    cv=s.private_rebind(cv,p.base.replacements,p.ROOT)
    decode=s.scalar_compact_v3.make_decoder(converter=cv,reference_decode=p.decode)
    s.forward_norm_cache.install(s.scalar_compact_v3.converter_of(decode),levels=(11,5))
    s.known_zero_inverse.install(s.scalar_compact_v3.converter_of(decode))
    decode=s.private_rebind(decode,{},p.ROOT)
    cv=s.scalar_compact_v3.converter_of(decode)
    sc=s.scalar_compact_v3.scope_of(cv)
    sc['payload_middle']=p.clone(s.weight_handoff_v3.payload_middle,sc)
    s.reverse_caches.install(cv)
    import reverse_root_lifetime
    initial_core=dict(zip(cv.__code__.co_freevars,cv.__closure__))['core'].cell_contents
    root_retirement='root_pre_partial' in initial_core.__globals__
    if root_retirement:
        reverse_root_lifetime.install(cv)
    s.install_decoder(decode)
    # The released decoder captures g in a closure; the later leader installer
    # expects the very same dictionary in globals. This is an alias, not a copy.
    decoder_cells=dict(zip(decode.__code__.co_freevars,decode.__closure__ or ()))
    assert 'g' in decoder_cells
    decode.__globals__['g']=decoder_cells['g'].cell_contents
    ns=types.SimpleNamespace(decode=decode)
    stats={'mode':mode,'source':'released Atakan base plus explicit D79 reconstruction',
           'missing_original_kit':True,'root_retirement':root_retirement,'patches':[]}
    if mode=='paired':
        sys.path[:0]=[str(TOOLS),str(BASE/'exp/new/a01')]
        import walk_bound
        settings=dict(ZN_PDL_BLOCKS='17,15,13,11',ZN_PDL2_FWDONLY='',
            ZN_PDL2_NPARK='1',ZN_PDL2_SHIFT='16,14,12,10',ZN_PDL2_SHIFTPARK='',
            ZN_PDL2_YSHARE='1',ZN_PDL2_HAND='7,8,9,10,11,12,13',ZN_PDL2_LATECONV='1',
            Z2_PDR_SHARE='1',Z2_PDR_BLOCKS='15,13,11',Z2_PDR_RBLOCKS='15,13,11',
            Z2_PDR_REV='1',Z2_PDR_LOCAL='1',Z2_PDR_LIVEB='1')
        assert os.environ.get('ZN_PDL2_NOCARRY','')!='1'
        os.environ.update(settings)
        stats['environment']=settings
        import dqi_zn_pdl2 as forward
        import dqi_z2_pdr as reverse
        stats['patches'].append({'name':'dqi_zn_pdl2','install':forward.install(km,ns)})
        stats['patches'].append({'name':'dqi_z2_pdr','install':reverse.install(km,ns)})
    elif mode!='unfused':
        raise ValueError(mode)
    cv=s.scalar_compact_v3.converter_of(ns.decode)
    # make_conv wraps the converter, so follow its closure for component access.
    while 'core' not in cv.__code__.co_freevars:
        cells=dict(zip(cv.__code__.co_freevars,cv.__closure__ or ()))
        assert 'orig' in cells,cv
        cv=cells['orig'].cell_contents
    core=dict(zip(cv.__code__.co_freevars,cv.__closure__))['core'].cell_contents
    solve=core.__globals__['look_root_cached'] if monic else core.__globals__['old'].look_solve
    stats['monic_root']=monic
    if mode=='paired':
        original=solve
        def solve(b,f,g,payloads,reverse=False,phase=None):
            import dqi_zn_pdl2 as fw
            import dqi_z2_pdr as rv
            if not reverse:
                # A fresh forward component starts a new symbolic circuit.
                fw.REC.clear();fw.CTX.clear();fw.HAND.clear()
                rv.ST.update(ctx={},pend={},rpend={})
                rv.DBG.clear()
            # Match make_conv's direction bookkeeping at the explicit-root seam.
            rv.ST.update(mode='rev' if reverse else 'fwd',bottom_done=False,post=None)
            assert not rv.ST['pend'],rv.ST['pend']
            try:
                return original(b,f,g,payloads,reverse=reverse,phase=phase)
            finally:
                rv.ST['mode']='-'
    return solve,stats
