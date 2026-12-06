"""Source-only composition of four pinned v150 mechanisms with D79 tensors.

The 705 pre-fit KMX shears are deliberately not invoked: this experiment only
changes Python generators. This is therefore not a byte-exact v150 replay.
Credit: the lineage starting from Syed Asad Ali, Ertuğrul Özer and Areeb Ali;
D74, 677 and 701 source mechanisms from the frozen Quantum 2026 repository.
"""
import hashlib,importlib.util,json,sys,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
PINNED=HERE/'inputs/pinned_sources'

def load(name, *, selector=False):
    path=PINNED/(name+'.py')
    source=path.read_text()
    modname='d79_pinned_'+name
    module=types.ModuleType(modname);module.__file__=str(path)
    sys.modules[modname]=module
    if selector:
        # The original import only supplies kickmix, which is already loaded.
        # Avoid importing an unrelated polynomial helper from the older ZIP.
        anchor='from src.dqi.polynomial import km'
        assert source.count(anchor)==1
        source=source.replace(anchor,'import kickmix as km')
    exec(compile(source,str(path),'exec'),module.__dict__)
    return module,hashlib.sha256(path.read_bytes()).hexdigest()

def install(context):
    P=context['P'];stats={'source_only':True,'prefit_KMX_shears':False,'pins':{}}
    division,dsha=load('fused_division')
    flags,fsha=load('conditional_flag')
    phase,psha=load('phase_source_v677r2a')
    selector,ssha=load('selector_701',selector=True)
    stats['pins'].update(fused_division=dsha,conditional_flag=fsha,
                         phase_source_v677r2a=psha,selector_701=ssha)
    stats['alternate_division_calls']=0
    original_nested=division.nested_norm
    def counted_nested(*args,**kwargs):
        stats['alternate_division_calls']+=1
        return original_nested(*args,**kwargs)
    division.nested_norm=counted_nested
    stats['division']=division.install(P,'nested_norm')
    stats['flags']=flags.install(P)
    stats['phase']=phase.install(context,mode='karatsuba',align=True,site_indices=range(16))
    selector.install(P.Adaptive)
    # D74 restores eight mirror callers absent from the paired-extractor base.
    # The earlier 580b checker already checks exactly the resulting 50-call
    # ABI, including calls == deferred == repaid. All other checks are identical.
    import install_stack_v580b as accounting
    assert accounting.LIVE['d66f_cubic20']==dict(calls=0,deferred=0,repaid=0)
    context['piece_states']['d66f_cubic20'].update(expected_calls=50,
        call_count_basis='42 paired-base calls plus the eight counted D74 alternate division returns')
    context['check_emission']=accounting.check_emission
    previous=P.emit
    def observed(*args,**kwargs):
        result=previous(*args,**kwargs)
        assert stats['phase']['calls']==16,stats['phase']
        assert [r['site'] for r in stats['phase']['changed']]==list(range(16)),stats['phase']
        assert stats['alternate_division_calls']==8,stats['alternate_division_calls']
        context['write']('d79_v150_parts.json',stats)
        return result
    P.emit=observed
    context['write']('d79_v150_parts.json',stats)
    return stats
