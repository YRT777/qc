import sys
from fractions import Fraction
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km
def run(prep1, steps, label):
    b=km.CircuitBuilder(); q=b.alloc_qubits(1); bit=b.alloc_bits(1)
    if prep1: b.x(q[0])
    b.hmr(q[0], bit[0])
    if 'xif' in steps:
        b.push_condition(bit[0]); b.x(q[0]); b.pop_condition()
    if 'zp' in steps:
        b.z_pow(q[0], Fraction(-3,4))
    c=b.finish_circuit()
    sim=km.Simulator(batch_size=1, debug_print=False, counting_operations=True, seed=1)
    sim.clear_for_shot(); sim.do(c)
    print(f'{label}: 初态 {"|1>" if prep1 else "|0>"} 相位 {float(sim.read_shot_phase(0)):+.3f} 终态 {[int(v[0]) for v in sim.read_across_shots(q)]}')
run(False, [], 'HMR')
run(False, ['xif'], 'HMR + 条件X')
run(False, ['xif','zp'], 'HMR + 条件X + z_pow(-0.75)')
run(True,  ['xif','zp'], '同上，初态|1>')
