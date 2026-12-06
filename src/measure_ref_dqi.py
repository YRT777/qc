"""量参考解码器：总 op 数、乘法调用次数、每次乘法的 Toffoli 代价。

做法：把 base builder 的 ixor_gf2_mul 包一层计数，再建完整电路。
"""
import sys
import time

sys.path.insert(0, 'data/raw/verifiers/dqi')
sys.path.insert(0, 'data/raw/verifiers/invsqrt')

import kickmix as km
import dqi_reference_circuit as R

N_CALLS = {'n': 0}
_orig = None


def patched(self, *a, **kw):
    N_CALLS['n'] += 1
    return _orig(self, *a, **kw)


def measure_single_mul(degree=12):
    """单独建一次 ixor_gf2_mul，量它的 Toffoli 数。"""
    b = km.CircuitBuilder()
    x = b.create_quantum_register(degree, 'x')
    y = b.create_quantum_register(degree, 'y')
    t = b.create_quantum_register(degree, 't')
    b.ixor_gf2_mul(x, y, target=t, field=km.GF2Field(degree))
    c = b.finish_circuit()
    st = c.operation_statistics()
    return c.num_qubits, st.num_toffoli_like


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 70
    m = int(sys.argv[2]) if len(sys.argv) > 2 else 4095

    q1, t1 = measure_single_mul(12)
    print('单次 ixor_gf2_mul：Q=%d  Toffoli=%d' % (q1, t1))

    _orig = km.CircuitBuilder.ixor_gf2_mul
    km.CircuitBuilder.ixor_gf2_mul = patched
    t0 = time.time()
    c = R.build_reference_circuit(m, n, 12)
    dt = time.time() - t0
    km.CircuitBuilder.ixor_gf2_mul = _orig

    st = c.operation_statistics()
    print('参考解码器 m=%d n=%d：Q=%d  Toffoli=%d  建电路 %.1f 秒' % (m, n, c.num_qubits, st.num_toffoli_like, dt))
    print('乘法调用 %d 次  单次 %d  ⇒ 乘法共 %d（占 %.1f%%）' % (
        N_CALLS['n'], t1, N_CALLS['n'] * t1, 100.0 * N_CALLS['n'] * t1 / max(st.num_toffoli_like, 1)))
