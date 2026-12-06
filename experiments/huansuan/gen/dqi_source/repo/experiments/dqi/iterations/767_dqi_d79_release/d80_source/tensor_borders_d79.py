"""Port ThemBones/R81 two-by-n tensors to the public-v12 Forney borders.

Source-level substitution only. Each selected call implements exactly the old
bilinear map on arbitrary initial targets, restores every operand, and uses no
ancilla, measurement or reset. The leader's original tensor validators run on
every installation. No zero-trace oracle or salt-dependent selection is used.

Credits: the lineage starting from Syed Asad Ali, Ertuğrul Özer and Areeb Ali;
ThemBones and R81-DQI-FOLD for rank-154/rank-224 product and dot tensors and
their exact validators/emitter. Upstream Apache-2.0 notices remain in inputs.
"""
from pathlib import Path
import gc
import hashlib
import inspect
import json
import sys
import types

HERE = Path(__file__).resolve().parent
TOOLS = HERE / 'inputs/leader/gen/dqi/tools'
sys.path.insert(0, str(TOOLS))
import dqi_int_prek as Product
import dqi_int_fdots as Dot

def blocks(n):
    """Use a rank-224 triple, rank-154 pair, or unchanged single product."""
    start = 0
    while n:
        k = 3 if n >= 3 and n != 4 else (2 if n >= 2 else 1)
        yield list(range(start, start+k))
        start += k
        n -= k

def distinct(words):
    flat = [str(q) for w in words for q in w]
    return all(len(w) == 12 for w in words) and len(flat) == len(set(flat))

def install(context):
    import monic_forney as M
    km = context['km']
    Product._field_check(km)
    Dot._field_check(km)
    Product._load()
    Dot._load()
    old_lower, old_upper = M.lower_border, M.upper_border
    stats = dict(mechanism='exact shared-product Forney borders', qubits_added=0,
                 hmr_added=0, resets_added=0, calls=[], aliases=[],
                 tensor_ranks=dict(product=Product.RANK, dots=Dot.COUNT),
                 source_pins={str(Path(M.__file__).relative_to(context['ROOT'])):
                              hashlib.sha256(Path(M.__file__).read_bytes()).hexdigest()},
                 original_source=dict(lower=inspect.getsource(old_lower),
                                      upper=inspect.getsource(old_upper)))
    def note(kind, n, saved):
        stats['calls'].append(dict(kind=kind, n=n, raw_T_saved=saved))
        context['write']('d79_tensor_borders.json', stats)
    def lower(builder, B, rhss):
        n = len(B)-1
        if len(rhss) != 2 or any(len(r) != n+1 for r in rhss):
            return old_lower(builder, B, rhss)
        if n < 2 or not distinct(list(B[:-1])+[w for r in rhss for w in r]):
            return old_lower(builder, B, rhss)
        saved = 0
        for group in blocks(n):
            if len(group) == 1:
                j = group[0]
                for rhs in rhss:
                    M.xor_product(builder, B[j], rhs[-1], rhs[j])
                continue
            saved += Product.fuse(builder, [r[-1] for r in rhss],
                                  [B[j] for j in group],
                                  [[r[j] for j in group] for r in rhss])
        note('lower', n, saved)
    def upper(builder, B, rhss):
        n = len(B)-1
        if len(rhss) != 2 or any(len(r) != n+1 for r in rhss):
            return old_upper(builder, B, rhss)
        if n < 2 or not distinct(list(B[:-1])+[w for r in rhss for w in r]):
            return old_upper(builder, B, rhss)
        saved = 0
        for group in blocks(n):
            if len(group) == 1:
                j = group[0]
                for rhs in rhss:
                    M.xor_product(builder, B[j], rhs[j], rhs[-1])
                continue
            payloads = [[r[j] for j in group]+[r[-1]] for r in rhss]
            assert Dot.fused_dots(builder, [B[j] for j in group], payloads, len(group))
            saved += 84*len(group)-Dot.COUNT[len(group)][0]
        note('upper', n, saved)
    # Imported aliases and cloned function globals both occur in this generator.
    # Replace references by identity; no text/bytecode heuristics or gate edits.
    scopes = {id(m.__dict__): m.__dict__ for m in list(sys.modules.values())
              if isinstance(m, types.ModuleType)}
    for obj in gc.get_objects():
        if isinstance(obj, types.FunctionType):
            scopes[id(obj.__globals__)] = obj.__globals__
    for scope in scopes.values():
        for key, value in list(scope.items()):
            if value is old_lower:
                scope[key] = lower
                stats['aliases'].append(str(scope.get('__name__', '?'))+'.'+key)
            elif value is old_upper:
                scope[key] = upper
                stats['aliases'].append(str(scope.get('__name__', '?'))+'.'+key)
    assert stats['aliases'], 'No active Forney border aliases were found'
    context['write']('d79_tensor_borders.json', stats)
    return stats
