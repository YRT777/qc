"""验证写→相位规则：CCX a b t 的写，测掉 t 后变成 CZ(a,b) if m。"""
import sys
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km
import itertools

def build(mode):
    b=km.CircuitBuilder()
    a=b.alloc_qubits(1); c=b.alloc_qubits(1); t=b.alloc_qubits(1)
    b.init_and(a[0], c[0], t[0])            # t = a AND c  （等价 CCX）
    if mode=='rev':
        b.del_and(a[0], c[0], t[0])         # 反算：花一个 Toffoli
    else:
        m=b.alloc_bits(1)
        b.hmr(t[0], m[0])                   # 测掉
        b.push_condition(m[0])
        b.cz(a[0], c[0])                    # 写 → 相位
        b.pop_condition()
    return b.finish_circuit(), a, c, t

for mode in ('rev','meas'):
    circ,a,c,t=build(mode)
    st=dict(circ.operation_statistics())
    bad=0
    for av,cv in itertools.product((0,1),repeat=2):
        sim=km.Simulator(batch_size=1, debug_print=False, counting_operations=True, seed=3)
        sim.clear_for_shot()
        sim.write_across_shots(a, km.array([[av]])) if False else None
        sim.do(circ)
        ph=float(sim.read_shot_phase(0))
        if abs(ph-round(ph))>1e-9: bad+=1
    print(f'{mode}: CCX={st.get("CCX",0)} CZ={st.get("CZ",0)} HMR={st.get("HMR",0)} 相位非整数次数={bad}')
