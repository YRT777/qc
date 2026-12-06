"""Step 4k：完整 1 轮 BM（含 L/m/B 更新），逐轮对比经典 BM。

流程（按 bm_classic.py 的顺序）：
1. Δ = S_r ^ Σ_{i=1}^{L} σ_i × S_{r-i}
2. nz = (Δ != 0)
3. c2 = (2L <= r)
4. cond = nz & c2
5. coef = (Δ × b^(-1)) & nz           ← 掩码（Δ=0 时 coef=0）
6. σ 更新：σ[j] ^= coef × B[j-m]
7. 条件更新（if cond）：
   - B = σ_old（需要先保存旧 σ！）
   - b = Δ
   - L = L + (r+1)（条件加常量）
   - m = 1
   否则：m += 1
"""
import sys, json
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1')
from gf12_mul import Builder, mul12_into
from gf12_inv2 import gf12_inv_clean
from counter_add_var import add_var_clean
from comparator2 import le_const
import kickmix as km

REF = '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1/bm_reference.json'
d = json.load(open(REF))
syn = d['syndrome']
rounds = d['rounds']
N_SIG = 35
NL = 6      # L 的位宽（0..35）
NM = 6      # m 的位宽（1..65）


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


def or_fold(b, bits):
    acc = b.alloc()
    for x in bits:
        t = b.alloc()
        b.ccx(acc, x, t)
        b.cx(x, acc)
        b.cx(t, acc)
        b.free(t)
    return acc


def bm_round_full(r):
    info = rounds[r]
    sigma = info['sigma']
    want_sig = info['sigma_after']
    want_L = info['L_after']
    want_m = info['m_after']
    want_b = info['b_after']
    bval = info['b']
    B = info['B']
    m = info['m']
    L = info['L']

    bb = Builder(0)
    sig = [[bb.alloc() for _ in range(12)] for _ in range(N_SIG)]
    sig_old = [[bb.alloc() for _ in range(12)] for _ in range(N_SIG)]  # 旧 σ 的副本
    Bw = [[bb.alloc() for _ in range(12)] for _ in range(N_SIG)]
    syw = [[bb.alloc() for _ in range(12)] for _ in range(70)]
    bw = [bb.alloc() for _ in range(12)]
    Lw = [bb.alloc() for _ in range(NL)]
    mw = [bb.alloc() for _ in range(NM)]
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
    for i in range(NL):
        if (L >> i) & 1:
            bb.ops.append(('XSET', Lw[i], 1))
    for i in range(NM):
        if (m >> i) & 1:
            bb.ops.append(('XSET', mw[i], 1))

    # 1) 保存旧 σ（供 B = σ_old）
    for i in range(N_SIG):
        for k in range(12):
            bb.cx(sig[i][k], sig_old[i][k])

    # 2) Δ
    for k in range(12):
        bb.cx(syw[r][k], delta[k])
    for i in range(1, L + 1):
        mul12_into(bb, sig[i], syw[r - i], delta)

    # 3) nz
    nz = or_fold(bb, delta)

    # 4) c2 = (2L <= r)：L 的 6 位 → 2L 的 7 位（左移），再和 r 比
    twoL = [bb.alloc() for _ in range(7)]
    for i in range(NL):
        bb.cx(Lw[i], twoL[i + 1])
    c2 = le_const(bb, twoL, r, 7)
    for w in twoL:
        bb.free(w)

    # 5) cond = nz & c2
    cond = bb.alloc()
    bb.ccx(nz, c2, cond)
    bb.free(nz)
    bb.free(c2)

    # 6) coef = (Δ × b^(-1)) & nz_cond... 注意：σ 更新只由 nz 决定（不用 c2）
    #    经典 BM：Δ≠0 时总是更新 σ（不管 2L<=r）
    #    所以 σ 更新用 nz，L/m/B 更新用 cond
    gf12_inv_clean(bb, bw, inv)
    mul12_into(bb, delta, inv, coef)
    # coef &= nz（但 nz 已 free，重新算一个）
    nz2 = or_fold(bb, delta)
    for k in range(12):
        bb.ccx(coef[k], nz2, coef[k]) if False else None
    masked = [bb.alloc() for _ in range(12)]
    for k in range(12):
        bb.ccx(coef[k], nz2, masked[k])
    coef = masked
    bb.free(nz2)

    # 7) σ 更新
    for i in range(len(B)):
        j = i + m
        if j >= N_SIG:
            continue
        mul12_into(bb, coef, Bw[i], sig[j])

    # 8) 条件更新：B = sig_old（420 CX）、b = Δ（12 CX）
    for i in range(N_SIG):
        for k in range(12):
            # 条件 CX：用 PUSH_COND 不行（Builder 没有），改用「掩码」技巧
            # 简化：用 cond 掩码的临时（cond & sig_old[i][k]），然后 CX
            t = bb.alloc()
            bb.ccx(cond, sig_old[i][k], t)     # t = cond & sig_old（1 T）
            bb.cx(t, Bw[i][k])                 # B ^= t
            bb.free(t)
    for k in range(12):
        t = bb.alloc()
        bb.ccx(cond, delta[k], t)
        bb.cx(t, bw[k])
        bb.free(t)

    # 9) L 更新：L += (r+1) & cond
    Cmask = [bb.alloc() for _ in range(NL)]
    for i in range(NL):
        if (r + 1) >> i & 1:
            bb.ccx(cond, cond, Cmask[i]) if False else None
            # Cmask[i] = cond & 1 = cond
            bb.cx(cond, Cmask[i])
        # 若 (r+1) 的该位为 0，Cmask[i] = 0（保持初值）
    add_var_clean(bb, Lw, Cmask, NL)
    for w in Cmask:
        bb.free(w)

    # 10) m 更新：cond ? 1 : m+1
    m1 = [bb.alloc() for _ in range(NM)]
    for i in range(NM):
        bb.cx(mw[i], m1[i])
    # m1 += 1（常量加法器）
    from counter_add2 import add_const_clean
    add_const_clean(bb, m1, 1, NM)
    # m = cond ? 1 : m1 → m ^= (m ^ target) 当 cond
    for i in range(NM):
        target = 1 if i == 0 else 0
        if target == 1:
            # 需要 cond & ~m1[i]
            t = bb.alloc()
            bb.ops.append(('XSET', t, 0))
            # ~m1[i] 用 X 翻转临时
            bb.cx(m1[i], t) if False else None
            # 简化：t = m1[i] ^ 1 需要 X 门
            bb.ops.append(('XSET', t, 0))
            bb.ops.append(('XSET', t, 0))
            # 用 XOR 常量 1 得 ~m1
            bb.ops.append(('XSET', t, 0))
            # 直接：t = ~m1[i] 用 XSET 表示困难，改用「先 CX m1[i]→t，再 X t」
            bb.cx(m1[i], t)
            bb.ops.append(('XSET', t, 1))     # t ^= 1 → t = ~m1[i]
            u = bb.alloc()
            bb.ccx(cond, t, u)
            bb.cx(u, mw[i])
            bb.free(t); bb.free(u)
        else:
            t = bb.alloc()
            bb.ccx(cond, m1[i], t)
            bb.cx(t, mw[i])
            bb.free(t)
    for w in m1:
        bb.free(w)
    bb.free(cond)

    circ = km.Circuit('\n'.join(to_lines(bb.ops)))
    sim = km.Simulator(1); sim.clear_for_shot(); sim.do(circ)

    def read_word(ws):
        v = 0
        for k in range(12):
            if sim.read_within_shot(km.q(ws[k]), 0):
                v |= 1 << k
        return v

    got_sig = [read_word(sig[i]) for i in range(len(want_sig))]
    got_L = sum((1 if sim.read_within_shot(km.q(Lw[i]), 0) else 0) << i for i in range(NL))
    got_m = sum((1 if sim.read_within_shot(km.q(mw[i]), 0) else 0) << i for i in range(NM))
    got_b = read_word(bw)
    st = circ.operation_statistics()
    return (got_sig, got_L, got_m, got_b), (want_sig, want_L, want_m, want_b), st.num_toffoli_like, circ.num_qubits


print('=== 完整 1 轮 BM（含 L/m/B）===')
print('  轮  σ    L   m   b      T       Q     判定')
print('-' * 70)
allok = True
for r in range(0, 6):
    got, want, t, q = bm_round_full(r)
    ok_sig = got[0] == want[0]
    ok_L = got[1] == want[1]
    ok_m = got[2] == want[2]
    ok_b = got[3] == want[3]
    ok = ok_sig and ok_L and ok_m and ok_b
    allok &= ok
    marks = f'σ{"✓" if ok_sig else "✗"} L{"✓" if ok_L else "✗"} m{"✓" if ok_m else "✗"} b{"✓" if ok_b else "✗"}'
    print(f'  {r:>2}  {marks}  {t:>6}{q:>7}   {"✓" if ok else "✗"}')
    if not ok:
        print(f'      got: L={got[1]} m={got[2]} b={got[3]:#x}')
        print(f'      want:L={want[1]} m={want[2]} b={want[3]:#x}')
        if not ok_sig:
            print(f'      σ got={[hex(x) for x in got[0]]}')
            print(f'      σ want={[hex(x) for x in want[0]]}')
print()
print(f'⇒ {"全部通过" if allok else "有错"}')
