"""GF(2^4) 乘法的可逆电路（kickmix），验证真值与 T 计数。

寄存器：a=q0..q3, b=q4..q7（输入量子比特），c=q8..q15（8 位结果，|0> 初态）
结构：
  1) 移位-加：for i in 0..3, j in 0..3: CCX b[i], a[j] -> c[i+j]      （16 CCX）
  2) 模约简（x^4=x+1）：对 k=0..3，c[4+k] 控制 c[k]、c[k+1]          （纯 CNOT，0 T）
  3) uncompute a,b（用同样的 16 CCX 逆序）→ 回到 |0>
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km


def gf4_mul_lines():
    L = []
    # 1) 移位-加
    for i in range(4):
        for j in range(4):
            L.append(f'CCX q{4+i} q{j} q{8+i+j}')
    # 2) 模约简：c[4+k] 非零 ⇒ c[k] ^= c[4+k], c[k+1] ^= c[4+k]
    for k in range(4):
        L.append(f'CX q{8+4+k} q{8+k}')
        if k+1 < 4:
            L.append(f'CX q{8+4+k} q{8+k+1}')
    return L


if __name__ == '__main__':
    L = gf4_mul_lines()
    print(f'电路行数: {len(L)}')
    ccx = sum(1 for x in L if x.startswith('CCX'))
    cx = sum(1 for x in L if x.startswith('CX '))
    print(f'  CCX: {ccx}, CX: {cx}')
    c = km.Circuit('\n'.join(L))
    st = c.operation_statistics()
    print(f'  kickmix 统计: Q={c.num_qubits}, 静态T={st.num_toffoli_like}')
    print(f'  ⇒ 与「16 CCX」一致' if ccx == 16 else '')
    # 验证真值：对每个 (a,b)，模拟并读 c
    import numpy as np
    def gf4_mul_int(a, b):
        r=0
        for i in range(4):
            if (b>>i)&1: r ^= (a<<i)
        # 模约简
        for k in range(4,8):
            if (r>>k)&1:
                r ^= (1<<k) ^ (1<<(k-4)) ^ (1<<(k-4+1)) if k-4+1<8 else 0
        return r & 0xF
    ok=0; tot=0
    for a in range(16):
        for b in range(16):
            tot+=1
            # 经典期望
            exp = gf4_mul_int(a,b)
            # 用 kickmix 仿真（每次 1 shot）
            sim = km.Simulator(batch_size=1, debug_print=False, seed=1)
            # 写初态：a 和 b 的比特
            bits = [(a>>i)&1 for i in range(4)] + [(b>>i)&1 for i in range(4)]
            kmask = km.array([km.q(i) for i in range(8)])
            sim.write_across_shots(kmask, np.array([[bool(x) for x in bits]]).T)
            sim.do(km.Circuit('\n'.join(L)))
            out = [int(np.asarray(sim.read_across_shots(km.q(8+i)))[0]) for i in range(4)]
            got = sum(x<<i for i,x in enumerate(out))
            if got == exp: ok+=1
    print(f'  真值验证: {ok}/{tot} 正确')
