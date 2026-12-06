"""Step 4i：1 轮 BM 的「算术部分」完整闭环（Δ → coef → σ 更新），单电路。

和之前分开测不同，这次全在一个电路里跑，验证「组合后仍正确」。

不包含 L/m/B 的更新（那些不影响 σ 的算术）。
"""
import sys, json
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1')
from gf12_mul import Builder, mul12_into
from gf12_inv2 import gf12_inv_clean
import kickmix as km

REF = '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1/bm_reference.json'
d = json.load(open(REF))
syn = d['syndrome']
rounds = d['rounds']

N_SIG = 35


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


def bm_round_arith(r):
    """完整的算术：Δ → coef → σ 更新。返回 (σ_after, T, Q)。"""
    info = rounds[r]
    sigma = info['sigma']
    want = info['sigma_after']
    delta_ref = info['delta']
    bval = info['b']
    B = info['B']
    m = info['m']
    L = info['L']

    bb = Builder(0)
    sig = [[bb.alloc() for _ in range(12)] for _ in range(N_SIG)]
    Bw = [[bb.alloc() for _ in range(12)] for _ in range(N_SIG)]
    syw = [[bb.alloc() for _ in range(12)] for _ in range(70)]
    bw = [bb.alloc() for _ in range(12)]
    delta = [bb.alloc() for _ in range(12)]
    coef = [bb.alloc() for _ in range(12)]
    inv = [bb.alloc() for _ in range(12)]

    # 输入
    for i in range(len(sigma)):
        for k in range(12):
            if (sigma[i] >> k) & 1:
                bb.ops.append(('XSET', sig[i][k], 1))
    for i in range(len(B)):
        for k in range(12):
            if (B[i] >> k) & 1:
                bb.ops.append(('XSET', Bw[i][k], 1))
    for j in range(70):
        for k in range(12):
            if (syn[j] >> k) & 1:
                bb.ops.append(('XSET', syw[j][k], 1))
    for k in range(12):
        if (bval >> k) & 1:
            bb.ops.append(('XSET', bw[k], 1))

    # 1) Δ = S_r ^ Σ_{i=1}^{L} σ_i × S_{r-i}
    for k in range(12):
        bb.cx(syw[r][k], delta[k])
    for i in range(1, L + 1):
        mul12_into(bb, sig[i], syw[r - i], delta)

    # 2) coef = Δ × b^(-1)
    gf12_inv_clean(bb, bw, inv)
    mul12_into(bb, delta, inv, coef)

    # 3) σ[j] ^= coef × B[j-m]
    for i in range(len(B)):
        j = i + m
        if j >= N_SIG:
            continue
        mul12_into(bb, coef, Bw[i], sig[j])

    circ = km.Circuit('\n'.join(to_lines(bb.ops)))
    sim = km.Simulator(1)
    sim.clear_for_shot()
    sim.do(circ)
    got = []
    for i in range(len(want)):
        v = 0
        for k in range(12):
            if sim.read_within_shot(km.q(sig[i][k]), 0):
                v |= 1 << k
        got.append(v)
    st = circ.operation_statistics()
    return got, want, delta_ref, st.num_toffoli_like, circ.num_qubits


print('=== 1 轮 BM 的算术闭环（Δ → coef → σ 更新，单电路）===')
print('  轮  L  m  期望σ_after              电路σ_after              T       Q     判定')
print('-' * 95)
allok = True
tested = 0
for r in range(0, 12):
    info = rounds[r]
    if info['delta'] == 0:
        continue      # Δ=0 时不更新（跳过，因为电路会除零）
    got, want, _, t, q = bm_round_arith(r)
    ok = got == want
    allok &= ok
    tested += 1
    gs = ','.join(f'{x:03x}' for x in got)[:24]
    ws = ','.join(f'{x:03x}' for x in want)[:24]
    print(f'  {r:>2}  {info["L"]}  {info["m"]}  {ws:<24}{gs:<24}{t:>7}{q:>7}   {"✓" if ok else "✗"}')
    if not ok:
        print(f'      got={[hex(x) for x in got]}')
        print(f'      want={[hex(x) for x in want]}')

print()
print(f'⇒ {tested} 轮：{"全部通过" if allok else "有错"}')
print()
print('⚠️ 注意：Δ=0 的轮次被跳过（因为真实电路要「不更新」，而这里是无条件算 σ 更新）')
print('   ⇒ 这暴露一个设计问题：Δ=0 时 coef = 0×inv(0) = 未定义（inv(0) 会算错）')
print('   ⇒ 真实电路需要「Δ=0 时不做更新」，即加条件')
