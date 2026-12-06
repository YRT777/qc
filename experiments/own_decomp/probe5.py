"""读 HMR 到底往经典位里写了什么：|0> 与 |1> 各测 8 个种子。"""
import sys
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km
for prep1 in (False, True):
    vals=[]; phs=[]
    for seed in range(8):
        b=km.CircuitBuilder(); q=b.alloc_qubits(1); bit=b.alloc_bits(1)
        if prep1: b.x(q[0])
        b.hmr(q[0], bit[0])
        c=b.finish_circuit()
        sim=km.Simulator(batch_size=1, debug_print=False, counting_operations=True, seed=seed)
        sim.clear_for_shot(); sim.do(c)
        vals.append(int(sim.read_across_shots(bit)[0][0]))
        phs.append(round(float(sim.read_shot_phase(0)),3))
    print(f'初态 {"|1>" if prep1 else "|0>"}: 写出的位 {vals}  相位 {phs}')
