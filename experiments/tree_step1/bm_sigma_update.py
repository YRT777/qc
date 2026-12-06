"""Step 4e：电路验证 BM 的 σ 更新（纯算术部分）。

BM 的 σ 更新：
    coef = Δ × b^(-1)
    σ[j] ^= coef × B[j-m]     （j = m .. m+len(B)-1）

T = 810（求逆）+ 81（coef）+ (L+1)×81（更新）

验证：用 bm_reference.json 的每轮 (σ, Δ, b, B, m)，对比 sigma_after。
"""
import sys, json
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1')
from gf12_mul import Builder, mul12_into, gf12_mul_ref
from gf12_inv2 import gf12_inv_clean
import kickmix as km

REF = '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1/bm_reference.json'
d = json.load(open(REF))
rounds = d['rounds']


def to_lines(ops):
    out = []
    for op in ops:
        if op[0] == 'XSET':
            if op[2]:
                out.append(f'X q{op[1]}')
        elif op[0] == 'CCX':
            out.append(f'CCX q{op[1]} q{op[2]} q{op[3]}')
        elif op[0] == 'CX':
            out.append(f'CX q{op[1]} q{op[2]}')
        else:
            out.append(f'HMR q{op[1]} b0')
    return out


def test_round(r, verbose=False):
    """用第 r 轮的输入做 σ 更新（不管 L/m/B 的条件，只验证算术）。"""
    info = rounds[r]
    sigma = info['sigma']
    want_after = info.get('sigma_after', [])
    delta = info['delta']
    bval = info['b']
    B = info['B']
    m = info['m']

    if not want_after:
        return None
    if delta == 0:
        return ('skip', 0)   # Δ=0 时经典 BM 不更新，但电路仍要算（结果应该相同）

    N_SIG = 35
    bb = Builder(0)
    sig_w = [[bb.alloc() for _ in range(12)] for _ in range(N_SIG)]
    B_w = [[bb.alloc() for _ in range(12)] for _ in range(N_SIG)]
    delta_w = [bb.alloc() for _ in range(12)]
    b_w = [bb.alloc() for _ in range(12)]
    coef_w = [bb.alloc() for _ in range(12)]
    inv_w = [bb.alloc() for _ in range(12)]

    # 输入
    for i in range(len(sigma)):
        for k in range(12):
            if (sigma[i] >> k) & 1:
                bb.ops.append(('XSET', sig_w[i][k], 1))
    for i in range(len(B)):
        for k in range(12):
            if (B[i] >> k) & 1:
                bb.ops.append(('XSET', B_w[i][k], 1))
    for k in range(12):
        if (delta >> k) & 1:
            bb.ops.append(('XSET', delta_w[k], 1))
        if (bval >> k) & 1:
            bb.ops.append(('XSET', b_w[k], 1))

    # coef = Δ × b^(-1)
    gf12_inv_clean(bb, b_w, inv_w)          # inv_w ^= b^(-1)
    mul12_into(bb, delta_w, inv_w, coef_w)  # coef_w ^= Δ × b^(-1)

    # σ[j] ^= coef × B[j-m]
    for i in range(len(B)):
        j = i + m
        if j >= N_SIG:
            continue
        mul12_into(bb, coef_w, B_w[i], sig_w[j])

    # 读 σ 的每个系数
    circ = km.Circuit('\n'.join(to_lines(bb.ops)))
    sim = km.Simulator(1)
    sim.clear_for_shot()
    sim.do(circ)
    got = []
    for i in range(len(want_after)):
        v = 0
        for k in range(12):
            if sim.read_within_shot(km.q(sig_w[i][k]), 0):
                v |= 1 << k
        got.append(v)
    st = circ.operation_statistics()
    return (got, want_after, st.num_toffoli_like, circ.num_qubits)


print('=== 电路 BM 的 σ 更新验证 ===')
print('  轮   L   m  期望σ_after              电路σ_after              T      Q   判定')
print('-' * 90)
allok = True
tested = 0
for r in range(0, 12):
    res = test_round(r)
    if res is None:
        continue
    if res[0] == 'skip':
        print(f'  {r:>2}  Δ=0，经典 BM 不更新（跳过对比）')
        continue
    got, want, t, q = res
    ok = got == want
    allok &= ok
    tested += 1
    gs = ','.join(f'{x:03x}' for x in got)[:30]
    ws = ','.join(f'{x:03x}' for x in want)[:30]
    print(f'  {r:>2}  {rounds[r]["L"]}   {rounds[r]["m"]}  {ws:<24}{gs:<24}{t:>6}{q:>6}   {"✓" if ok else "✗"}')
    if not ok and tested <= 2:
        print(f'      got={[hex(x) for x in got]}')
        print(f'      want={[hex(x) for x in want]}')

print()
print(f'⇒ {tested} 轮对比：{"全部通过" if allok else "有错"}')
