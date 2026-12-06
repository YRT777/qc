"""验证「HMR + 条件置位 + z_pow」能否实现任意角度 θ·m 的相位（并抵消 HMR 自带的 π）。"""
import sys
from fractions import Fraction
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km

def phase_of(prep1, theta):
    b=km.CircuitBuilder()
    q=b.alloc_qubits(1); bit=b.alloc_bits(1)
    if prep1: b.x(q[0])
    b.hmr(q[0], bit[0])
    b.push_condition(bit[0]); b.x(q[0]);      b.pop_condition()   # q = |m>
    b.z_pow(q[0], Fraction(theta)-1)                              # 补偿 HMR 的 π
    b.push_condition(bit[0]); b.x(q[0]);      b.pop_condition()   # 复位
    c=b.finish_circuit()
    sim=km.Simulator(batch_size=1, debug_print=False, counting_operations=True, seed=1)
    sim.clear_for_shot(); sim.do(c)
    return float(sim.read_shot_phase(0))

for th in (Fraction(1,4), Fraction(1,3), Fraction(3,8)):
    p0=phase_of(False, th); p1=phase_of(True, th)
    print(f'θ={float(th):.4f}: 初态|0> 相位 {p0:+.4f}（应 0）, |1> 相位 {p1:+.4f}（应 {float(th):+.4f}）')
