"""GF(2^4) 的 Berlekamp-Massey 可逆电路（4 轮，NSYM=4）。

关键洞察（论文的「条件路由」）：
  经典 BM 的两种分支（replace / retain）在 C 上的更新**完全相同**：
      C_new = C_old − coef·x^m·B
  差别只在 B/b/L/m 的更新。

  因此：
  - C 的更新「无条件做」（不需要判断）
  - B/b/L/m 的更新用「条件」（PUSH_CONDITION）
  - **不需要存 C_old**（因为 C_old = C_new + coef·x^m·B，可逆）

寄存器规划（GF(2^4)，L ≤ 2）：
  S: q0..q15（4 个 syndrome，每个 4 位）
  C: q16..q27（3 个系数 × 4 位，L ≤ 2）
  B: q28..q39（3 个系数 × 4 位）
  b: q40..q43（discrepancy，4 位）
  L/m: q44..q49（小整数，3+3 位）
  coef: q50..q53（d/b，4 位）
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

PRIM = 0b10011
def gf_mul(a, b):
    r = 0
    while b:
        if b & 1: r ^= a
        b >>= 1; a <<= 1
        if a & 0x10: a ^= PRIM
    return r & 0xF
def gf_inv(a):
    assert a != 0
    r = 1
    for _ in range(14): r = gf_mul(r, a)
    return r

def bm_classic(synd):
    """经典 BM（参考实现）"""
    C=[1]; B=[1]; L=0; m=1; b=1
    for i in range(len(synd)):
        d = synd[i]
        for j in range(1, L+1):
            if j < len(C): d ^= gf_mul(C[j], synd[i-j])
        if d == 0:
            m += 1
        elif 2*L <= i:
            T=C[:]; coef=gf_mul(d, gf_inv(b))
            need=len(B)+m
            while len(C)<need: C.append(0)
            for j in range(len(B)): C[j+m] ^= gf_mul(coef, B[j])
            L=i+1-L; B=T; b=d; m=1
        else:
            coef=gf_mul(d, gf_inv(b))
            need=len(B)+m
            while len(C)<need: C.append(0)
            for j in range(len(B)): C[j+m] ^= gf_mul(coef, B[j])
            m += 1
    return C[:L+1]


class GF4MulCircuit:
    """GF(2^4) 乘法的可逆电路块（16 CCX），带 ancilla 清理。"""
    def __init__(self):
        self.lines = []
    def mul_into(self, a_bits, b_bits, c_bits):
        """c ^= a*b（c 初态 |0>）。16 CCX + 模约简。"""
        L = self.lines
        for i in range(4):
            for j in range(4):
                L.append(f'CCX q{b_bits[i]} q{a_bits[j]} q{c_bits[i+j]}')
        # 模约简：c[4+k] 控制 c[k]（纯 CNOT）
        for k in range(4):
            L.append(f'CX q{c_bits[4+k]} q{c_bits[k]}')
            if k+1 < 4:
                L.append(f'CX q{c_bits[4+k]} q{c_bits[k+1]}')
    def mul_out(self, a_bits, b_bits, c_bits):
        """逆序（uncompute）"""
        L = self.lines
        for k in reversed(range(4)):
            if k+1 < 4:
                L.append(f'CX q{c_bits[4+k]} q{c_bits[k+1]}')
            L.append(f'CX q{c_bits[4+k]} q{c_bits[k]}')
        for i in reversed(range(4)):
            for j in reversed(range(4)):
                L.append(f'CCX q{b_bits[i]} q{a_bits[j]} q{c_bits[i+j]}')


if __name__ == '__main__':
    print('=== 验证 GF4MulCircuit 正确性（与经典 gf_mul 对比）===')
    mc = GF4MulCircuit()
    a=[0,1,2,3]; bq=[4,5,6,7]; c=[8,9,10,11,12,13,14,15]
    mc.mul_into(a, bq, c)
    ok=0; tot=0
    for x in range(16):
        for y in range(16):
            tot+=1
            sim = km.Simulator(batch_size=1, debug_print=False, seed=1)
            sim.use_same_registers_as(km.Circuit('\n'.join(mc.lines)))
            bits=[(x>>i)&1 for i in range(4)]+[(y>>i)&1 for i in range(4)]
            sim.write_across_shots(km.array([km.q(i) for i in range(8)]),
                                   np.array([[bool(v) for v in bits]]).T)
            sim.do(km.Circuit('\n'.join(mc.lines)))
            got=sum(int(np.asarray(sim.read_across_shots(km.q(8+i)))[0])<<i for i in range(4))
            if got == gf_mul(x,y): ok+=1
    print(f'  {ok}/{tot} 正确')
    print()
    print('=== BM 的「C 更新」是否无条件（这是条件路由的前提）===')
    rng=np.random.default_rng(0)
    for trial in range(3):
        synd=[int(v) for v in rng.integers(0,16,4)]
        C=bm_classic(synd)
        print(f'  synd={synd} → Λ={C}')
