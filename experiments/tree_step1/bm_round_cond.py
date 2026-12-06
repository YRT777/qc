"""Step 4i-2：加「Δ=0」的条件（coef 被 nz 掩码），验证 Δ=0 的轮次 σ 不变。

nz = (Δ != 0)：12 位 OR 树
coef_masked[k] = coef[k] & nz

这样 Δ=0 时 coef=0 → σ 不更新（即使 inv(0) 算出垃圾，垃圾×0=0）。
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


def or_tree(b, bits):
    """返回 OR(bits) 的 wire（每输入 2 CCX）。"""
    acc = b.alloc()
    for x in bits:
        t = b.alloc()
        b.ccx(acc, x, t)      # t = acc & x
        b.cx(acc, acc) if False else None
        # acc |= x：acc = acc ^ x ^ (acc & x)
        b.cx(x, acc) if False else None
        # 正确做法：先记 t = acc & x，然后 acc ^= x，然后 acc ^= t
        pass
    return acc


def or_fold(b, bits):
    """OR 折叠：acc = 0；for x: acc = acc | x（用 t = acc&x; acc ^= x; acc ^= t）"""
    acc = b.alloc()
    for x in bits:
        t = b.alloc()
        b.ccx(acc, x, t)      # t = acc & x（1 T）
        b.cx(x, acc)          # acc ^= x
        b.cx(t, acc)          # acc ^= t → acc = acc | x
        b.free(t)
    return acc


def bm_round(r, use_cond=True):
    info = rounds[r]
    sigma = info['sigma']
    want = info['sigma_after']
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

    # Δ
    for k in range(12):
        bb.cx(syw[r][k], delta[k])
    for i in range(1, L + 1):
        mul12_into(bb, sig[i], syw[r - i], delta)

    # coef = Δ × b^(-1)
    gf12_inv_clean(bb, bw, inv)
    mul12_into(bb, delta, inv, coef)

    if use_cond:
        # nz = (Δ != 0)，掩码 coef
        nz = or_fold(bb, delta)
        masked = [bb.alloc() for _ in range(12)]
        for k in range(12):
            bb.ccx(coef[k], nz, masked[k])     # masked = coef & nz
        coef = masked

    # σ 更新
    for i in range(len(B)):
        j = i + m
        if j >= N_SIG:
            continue
        mul12_into(bb, coef, Bw[i], sig[j])

    circ = km.Circuit('\n'.join(to_lines(bb.ops)))
    sim = km.Simulator(1); sim.clear_for_shot(); sim.do(circ)
    got = []
    for i in range(len(want)):
        v = 0
        for k in range(12):
            if sim.read_within_shot(km.q(sig[i][k]), 0):
                v |= 1 << k
        got.append(v)
    st = circ.operation_statistics()
    return got, want, st.num_toffoli_like, circ.num_qubits


print('=== 加 nz 条件后（含 Δ=0 的轮次）===')
print('  轮  L  Δ       期望σ_after              电路σ_after              T      判定')
print('-' * 88)
allok = True
for r in range(0, 14):
    info = rounds[r]
    got, want, t, q = bm_round(r, use_cond=True)
    ok = got == want
    allok &= ok
    gs = ','.join(f'{x:03x}' for x in got)[:20]
    ws = ','.join(f'{x:03x}' for x in want)[:20]
    dv = '0' if info['delta'] == 0 else f'{info["delta"]:03x}'
    print(f'  {r:>2}  {info["L"]}  {dv:>5}  {ws:<22}{gs:<22}{t:>7}   {"✓" if ok else "✗"}')
    if not ok:
        print(f'      got={[hex(x) for x in got]}')
        print(f'      want={[hex(x) for x in want]}')

print()
print(f'⇒ 14 轮：{"全部通过（含 Δ=0 的轮次 σ 不变）" if allok else "有错"}')
