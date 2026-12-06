"""标定 z_pow 的相位约定：对 |0> 与 |1> 各测一次。"""
import sys
from fractions import Fraction
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km
def run(prep1, e):
    b=km.CircuitBuilder()
    q=b.alloc_qubits(1)
    if prep1: b.x(q[0])
    b.z_pow(q[0], Fraction(e))
    c=b.finish_circuit()
    sim=km.Simulator(batch_size=1, debug_print=False, counting_operations=True, seed=1)
    sim.clear_for_shot(); sim.do(c)
    return float(sim.read_shot_phase(0))
for e in (Fraction(1,4), Fraction(1,2), Fraction(-1,4)):
    print(f'e={float(e):+.3f}: |0>→{run(False,e):+.3f}  |1>→{run(True,e):+.3f}')
