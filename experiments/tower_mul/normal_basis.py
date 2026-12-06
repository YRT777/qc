"""验 normal basis 下 GF(2^12) 乘法 = 长度 12 的循环卷积。"""
import sys
sys.path.insert(0,'experiments/d15')
import kickmix as km
F=km.GF2Field(12)

def elems():
    return list(range(1,4096))

def is_normal(b):
    """{b, b^2, b^4, ..., b^2048} 是否线性无关（张成整个域）。"""
    basis=[]; x=b
    for _ in range(12):
        basis.append(x); x=F.mul(x,x)
    # 高斯消元验线性无关
    rows=[[ (v>>i)&1 for i in range(12)] for v in basis]
    r=0
    for c in range(12):
        p=next((i for i in range(r,12) if rows[i][c]), None)
        if p is None: return False
        rows[r],rows[p]=rows[p],rows[r]
        for i in range(12):
            if i!=r and rows[i][c]:
                rows[i]=[a^b for a,b in zip(rows[i],rows[r])]
        r+=1
    return True

def conv(a_bits, b_bits):
    """循环卷积（长度 12）：c_k = sum_{i+j=k mod 12} a_i b_j。"""
    c=[0]*12
    for i in range(12):
        if not a_bits[i]: continue
        for j in range(12):
            if b_bits[j]: c[(i+j)%12]^=1
    return c

def to_bits_coeffs(x):
    """普通多项式基下的系数位。"""
    return [(x>>i)&1 for i in range(12)]

def from_bits(bits):
    return sum(b<<i for i,b in enumerate(bits))

if __name__=='__main__':
    beta=None
    for b in range(2,4096):
        if is_normal(b): beta=b; break
    print('normal element:', beta)
    # 用 normal basis 表示：x = sum x_i beta^{2^i}
    import random
    rng=random.Random(1)
    ok=0
    for _ in range(20):
        a=rng.randrange(1,4096); b=rng.randrange(1,4096)
        # 转到 normal basis 坐标
        powb=[beta]
        for _ in range(11): powb.append(F.mul(powb[-1],powb[-1]))
        def coords(x):
            # 解线性系统：对每个比特位 k，sum_i c_i * powb_i[k] = x[k]
            rows=[[(powb[i]>>k)&1 for i in range(12)]+[(x>>k)&1] for k in range(12)]
            for c in range(12):
                p=next((i for i in range(c,12) if rows[i][c]), None)
                if p is None: return None
                rows[c],rows[p]=rows[p],rows[c]
                for i in range(12):
                    if i!=c and rows[i][c]:
                        rows[i]=[u^v for u,v in zip(rows[i],rows[c])]
            return [rows[i][12] for i in range(12)]
        ca, cb = coords(a), coords(b)
        if ca is None or cb is None: continue
        cc = conv(ca, cb)
        prod = 0
        for i,bit in enumerate(cc):
            if bit: prod = F.add(prod, powb[i])
        ok += (prod == F.mul(a,b))
    print(f'卷积模型对拍 20 组，正确 {ok} 组')
