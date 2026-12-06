"""Fuse the explicit-root pair of product rows, and add the generic frame-8 window.

The outer tensor substitution is an all-input bilinear identity. The frame-8
route uses the same dimension-generic, predicate-preserving forward window
already used at frame 11. Width is still hard-capped by the complete builder.
Credits: the lineage starting from Syed Asad Ali, Ertuğrul Özer and Areeb Ali;
D64d window work; ThemBones/R81 shared-product tensors.
"""
import gc
import inspect
import sys
import textwrap
import types
from tensor_borders_d79 import Product, blocks, distinct, install as small_install

def install(context, *, window8=True):
    small=small_install(context)
    P=context['P'];stats=dict(plain_borders=small,outer_calls=[],window8_calls=[],window8_selected=window8)
    def fused(builder,coefficients,heads,targets):
        assert len(heads)==len(targets)==2
        n=len(coefficients)
        assert all(len(t)==n for t in targets)
        assert distinct(list(coefficients)+list(heads)+[w for t in targets for w in t])
        saved=0
        for group in blocks(n):
            if len(group)==1:
                j=group[0]
                for h,t in zip(heads,targets):
                    P.NewOuter.xor_product(builder,h,coefficients[j],t[j])
            else:
                saved+=Product.fuse(builder,heads,[coefficients[j] for j in group],
                                    [[t[j] for j in group] for t in targets])
        stats['outer_calls'].append(dict(n=n,raw_T_saved=saved))
        context['write']('d79_wide_tensor.json',stats)
    replacements={}
    targets=[(P.NewOuter,'emit_prefix',8),(P.NewOuter,'emit_closing',8),
             (P.P.Seam,'outer_closing_with_inverse',4)]
    for owner,name,indent in targets:
        # D66f wraps the seam to merge its inverse mask. Patch its underlying
        # generator and rebind that closure below; preserve the debt wrapper.
        old=inspect.unwrap(getattr(owner,name))
        assert not old.__closure__
        source=textwrap.dedent(inspect.getsource(old))
        pad=' '*indent
        first=(pad+'for coefficient, target in zip(B[:-1], even):\n'
               +pad+'    xor_product(builder, H, coefficient, target)\n')
        second=(pad+'for coefficient, target in zip(B[:-1], A[:-1]):\n'
                +pad+'    xor_product(builder, q, coefficient, target)\n')
        pattern=first+second if name=='emit_prefix' else second+first
        assert source.count(pattern)==1,(name,'outer pair source changed')
        source=source.replace(pattern,pad+'d79_fused(builder,B[:-1],[H,q],[even,A[:-1]])\n')
        ns=dict(old.__globals__,d79_fused=fused)
        exec(compile(source,__file__+':'+name,'exec'),ns)
        replacements[old]=ns[name]
    scopes={id(m.__dict__):m.__dict__ for m in list(sys.modules.values()) if isinstance(m,types.ModuleType)}
    for obj in gc.get_objects():
        if isinstance(obj,types.FunctionType):scopes[id(obj.__globals__)]=obj.__globals__
    aliases=[]
    for scope in scopes.values():
        for key,value in list(scope.items()):
            for old,new in replacements.items():
                if value is old:
                    scope[key]=new;aliases.append(str(scope.get('__name__','?'))+'.'+key)
    for obj in gc.get_objects():
        if not isinstance(obj,types.FunctionType):
            continue
        for key,cell in zip(obj.__code__.co_freevars,obj.__closure__ or ()):
            try:value=cell.cell_contents
            except ValueError:continue
            for old,new in replacements.items():
                if value is old:
                    cell.cell_contents=new
                    aliases.append('closure:'+obj.__qualname__+'.'+key)
        wrapped=getattr(obj,'__wrapped__',None)
        for old,new in replacements.items():
            if wrapped is old:obj.__wrapped__=new
    stats['outer_aliases']=aliases
    original=P.NewCore.frame
    def frame(builder,A,B,rhss,monic,inverse,previous=None,context=None,closing=False):
        if window8 and not monic and context is not None and len(B)==8:
            stats['window8_calls'].append(dict(inverse=inverse,closing=closing,
                                               live_at_entry=builder.num_allocated_qubits))
            return P.NewWindow.emit(builder,A,B,rhss,inverse,previous,context,closing)
        return original(builder,A,B,rhss,monic,inverse,previous,context,closing)
    P.NewCore.frame=frame
    old_emit=P.emit
    def observed(*args,**kwargs):
        result=old_emit(*args,**kwargs)
        assert len(stats['outer_calls'])==2,stats
        assert len(stats['window8_calls'])==(2 if window8 else 0),stats
        context['write']('d79_wide_tensor.json',stats)
        return result
    P.emit=observed
    P.assert_bindings()
    return stats
