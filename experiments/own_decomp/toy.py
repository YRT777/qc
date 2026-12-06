"""玩具：4 比特 x。两种写法都验相位正确性，再比 Toffoli。"""
import sys, math
from fractions import Fraction
sys.path.insert(0,'data/raw/verifiers/invsqrt')
import kickmix as km
import numpy as np

W=6; N=4; MAX=(1<<N)-1
def w_of(x): return int(round((1<<W)/math.sqrt(x))) & ((1<<W)-1)
TABLE=[0]+[w_of(x) for x in range(1,MAX+1)]
TARGET=[0]+[Fraction(w_of(x),1<<W) for x in range(1,MAX+1)]   # 单位：turns

def build_reversible():
    b=km.CircuitBuilder()
    x=b.create_quantum_register(N,'x'); t=b.alloc_qubits(W)
    b.init_lookup(table=TABLE, address=x, target=t)
    for k in range(W):                      # 相位：对第 k 位施加 weight 2^k/2^W
        b.z_pow(t[k], Fraction(1<<k, 1<<W))
    b.del_lookup(table=TABLE, address=x, target=t)
    return b.finish_circuit(), x, t

def build_measured():
    b=km.CircuitBuilder()
    x=b.create_quantum_register(N,'x'); t=b.alloc_qubits(W)
    bits=b.alloc_bits(W)
    b.init_lookup(table=TABLE, address=x, target=t)
    for k in range(W):
        b.hmr(t[k], bits[k])                # 测掉：不做反查
        b.push_condition(bits[k])
        b.z(t[k])                           # |m> 上做 Z ⇒ 相位 (-1)^m
        b.pop_condition()
        b.push_condition(bits[k])
        b.x(t[k])                           # 复位到 |0>
        b.pop_condition()
    return b.finish_circuit(), x, t

def to_bits(vals, w):
    v=np.asarray(vals,dtype=np.uint64)
    return ((v[None,:] >> np.arange(w,dtype=np.uint64)[:,None]) & 1) == 1

def verify(circ, xreg, treg, name):
    st=dict(circ.operation_statistics())
    sim=km.Simulator(batch_size=1, debug_print=False, counting_operations=True, seed=7)
    worst=0.0; ok=True
    for xv in range(1,MAX+1):
        sim.clear_for_shot()
        sim.write_across_shots(xreg, to_bits([xv], N))
        sim.do(circ)
        rb=sim.read_across_shots(xreg)
        back=int(sum(int(rb[i][0])<<i for i in range(len(rb))))
        dirty=bool(np.any(sim.read_across_shots(treg)))
        ph=float(sim.read_shot_phase(0))
        d=abs(((ph-TARGET[xv])+0.5)%1.0-0.5)
        worst=max(worst,d)
        if back!=xv or dirty: ok=False
    print(f'{name}: Q={circ.num_qubits} CCX={st.get("CCX",0)} HMR={st.get("HMR",0)} CX={st.get("CX",0)} | x复原与清零 {"OK" if ok else "FAIL"} | 最大相位误差 {worst:.2e} turns')
    return st

cA,xA,tA=build_reversible(); sA=verify(cA,xA,tA,'查表+反查')
cB,xB,tB=build_measured();   sB=verify(cB,xB,tB,'查表+测量')
print(f'\nToffoli: {sA.get("CCX",0)} → {sB.get("CCX",0)}（{(sB.get("CCX",0)/max(sA.get("CCX",0),1)-1)*100:+.0f}%）')
