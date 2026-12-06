import sys, math
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/verifiers/invsqrt')
import numpy as np
import kickmix as km
import verify_submission_invsqrt as V

for tag, path in [('原版', 'data/raw/public_parts/d14_ahoirg/invsqrt.kmb'), ('重分配', '/tmp/q_v28_c.kmb')]:
    c = km.Circuit.from_file(path)
    spec = V.ProblemSpecInvSqrt.for_n_p(10)
    xr, aux = V.validate_registers(c, spec)
    xs = np.array([1, 2, 3, 161], dtype=np.uint64)
    sim = km.Simulator(batch_size=len(xs), debug_print=False, counting_operations=False, seed=0)
    sim.clear_for_shot()
    sim.write_across_shots(xr, V.to_bits(xs, spec.width))
    sim.do(c)
    xb = V.from_bits(sim.read_across_shots(xr))
    auxnz = bool(sim.read_across_shots(aux).any())
    ph = np.array([V.half_turns_to_units(sim.read_shot_phase(i)) for i in range(len(xs))])
    true = np.array([round(((1.0 / math.sqrt(float(x))) % 1.0) * 2**64) % 2**64 for x in xs], dtype=np.uint64)
    err = (ph - true).view(np.int64)
    print(f"{tag}: x回读={list(xb)} 期望={list(xs)} 对={np.array_equal(xb, xs)}")
    print(f"      辅助位非零={auxnz}  相位误差={list(err)}")
