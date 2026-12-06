"""验规则：确定值 |1> 的临时位测掉后，NEG if m 能否抵消相位。"""
import sys
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km
def run(prep1, neg, seeds=6):
    out=[]
    for seed in range(seeds):
        b=km.CircuitBuilder(); q=b.alloc_qubits(1); bit=b.alloc_bits(1)
        if prep1: b.x(q[0])
        b.hmr(q[0], bit[0])
        if neg: b.neg_if(bit[0])
        c=b.finish_circuit()
        sim=km.Simulator(batch_size=1, debug_print=False, counting_operations=True, seed=seed)
        sim.clear_for_shot(); sim.do(c)
        out.append((int(sim.read_across_shots(bit)[0][0]), round(float(sim.read_shot_phase(0)),3)))
    return out
print('|1> 测 + 无修正:', run(True, False))
print('|1> 测 + NEG if m:', run(True, True))
print('|0> 测 + 无修正:', run(False, False))
print('|0> 测 + NEG if m:', run(False, True))
