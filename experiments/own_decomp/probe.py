"""探 HMR 的语义：对 |1> 测一次，看状态与相位。"""
import sys
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km
import numpy as np

def run(setup, label):
    b=km.CircuitBuilder()
    q=b.alloc_qubits(1); bit=b.alloc_bits(1)
    setup(b,q,bit)
    c=b.finish_circuit()
    sim=km.Simulator(batch_size=1, debug_print=False, counting_operations=True, seed=1)
    sim.clear_for_shot()
    sim.do(c)
    st=sim.read_across_shots(q)
    ph=sim.read_shot_phase(0)
    print(f'{label}: 终态 q={[int(v[0]) for v in st]} 相位={float(ph):+.3f} turns')
    return c

run(lambda b,q,bit: b.x(q[0]), '|0> → X → 终态（基准）')
run(lambda b,q,bit: (b.x(q[0]), b.hmr(q[0],bit[0])), '|1> → HMR')
run(lambda b,q,bit: (b.hmr(q[0],bit[0])), '|0> → HMR')
run(lambda b,q,bit: (b.hmr(q[0],bit[0]), b.push_condition(bit[0]), b.z(q[0]), b.pop_condition()), '|0> → HMR → Z(条件)')
