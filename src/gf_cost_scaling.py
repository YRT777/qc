"""量 kickmix 的 gf2 乘法随 degree 的增长，反推分解族。

判据：
  完全平方（cost(d) ∝ d^2）⇒ 校本书（schoolbook）
  折半（cost(2d)/cost(d) ≈ 3）⇒ Karatsuba
  折半再折半（≈ 9/2^n）⇒ 多层 Karatsuba
"""
import sys

sys.path.insert(0, 'data/raw/verifiers/invsqrt')
import kickmix as km

rows = []
for d in (3, 4, 6, 8, 9, 12, 15, 16, 18, 20, 24):
    try:
        f = km.GF2Field(d)
    except Exception as e:
        print('degree %d 建域失败: %s' % (d, str(e)[:40]))
        continue
    if not km.GF2Field.is_irreducible(f.modulus):
        continue
    b = km.CircuitBuilder()
    x = b.create_quantum_register(d, 'x')
    y = b.create_quantum_register(d, 'y')
    t = b.create_quantum_register(d, 't')
    b.ixor_gf2_mul(x, y, target=t, field=f)
    c = b.finish_circuit()
    st = c.operation_statistics()
    rows.append((d, c.num_qubits, st.num_toffoli_like))

print('%4s %6s %10s %10s' % ('degree', 'Q', 'Toffoli', '每比特'))
for d, q, t in rows:
    print('%4d %6d %10d %10.2f' % (d, q, t, t / d))

print()
print('相邻倍数（看是否接近 3 = Karatsuba 折半）:')
for (d1, _, t1), (d2, _, t2) in zip(rows, rows[1:]):
    if d2 == 2 * d1:
        print('  d=%d→%d  cost 比 %.2f  （校本书应为 ~4，Karatsuba 应为 ~3）' % (d1, d2, t2 / t1))
