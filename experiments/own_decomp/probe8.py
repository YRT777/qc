"""看 kickmix 原语各自的 Toffoli 成本：init_and / del_and / cx / ccx。"""
import sys
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km
def cost(fn, label):
    b=km.CircuitBuilder()
    a=b.alloc_qubits(1); c=b.alloc_qubits(1); t=b.alloc_qubits(1)
    fn(b,a[0],c[0],t[0])
    st=dict(b.finish_circuit().operation_statistics())
    print(f'{label:22s} CCX={st.get("CCX",0)} CZ={st.get("CZ",0)} HMR={st.get("HMR",0)} CX={st.get("CX",0)}')
cost(lambda b,x,y,t: b.init_and(x,y,t), 'init_and')
cost(lambda b,x,y,t: (b.init_and(x,y,t), b.del_and(x,y,t)), 'init_and + del_and')
cost(lambda b,x,y,t: b.ccx(x,y,t), 'ccx')
cost(lambda b,x,y,t: (b.ccx(x,y,t), b.ccx(x,y,t)), 'ccx 两次（算+反算）')
