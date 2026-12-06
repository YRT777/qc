"""Step 5：完整 1 轮 BM（10 步），验证 4 个状态（σ, L, m, b）。

步骤（严格按经典 BM 的顺序）：
 1. Δ = S_r ^ Σ_{i=1}^{L} σ_i × S_{r-i}
 2. nz = (Δ != 0)
 3. c2 = (2L <= r)         ← 用旧 L
 4. cond = nz & c2
 5. 保存旧 σ（sig_old）
 6. coef = (Δ × b^(-1)) & nz
 7. σ 更新：σ[j] ^= coef × B[j-m]
 8. 条件 B = sig_old、b = Δ
 9. 条件 L += (r+1)
10. m = cond ? 1 : m+1
"""
import sys, json
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1')
from gf12_mul import mul12_into
from builder2 import Builder2 as Builder, to_lines
from gf12_inv2 import gf12_inv_clean
from counter_add_var import add_var_clean
from counter_add2 import add_const_clean
from comparator2 import le_const
import kickmix as km

REF = '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1/bm_reference.json'
d = json.load(open(REF))
syn = d['syndrome']
rounds = d['rounds']
N_SIG = 35
NL = 6
NM = 6



def or_fold(b, bits):
    acc = b.alloc()
    for x in bits:
        t = b.alloc()
        b.ccx(acc, x, t)
        b.cx(x, acc)
        b.cx(t, acc)
        b.free(t)
    return acc


def bm_round_full(b, sig, B, bw, Lw, mw, synw, r):
    """就地更新 (sig, B, bw, Lw, mw)。返回本轮 T 增量由外部统计。"""
    L_val = 0  # 未知（量子），但 c2 需要「用旧 L 的量子值」，直接用量子比较器

    # 1. Δ
    delta = [b.alloc() for _ in range(12)]
    for k in range(12):
        b.cx(synw[r][k], delta[k])
    # 注意：Σ_{i=1}^{L} 需要「按 L 的值循环」→ 但 L 是量子的！
    # ⇒ 必须「无条件算所有 35 项，用「i <= L」的条件掩码
    # 这里先按「最多 35 项」无条件算，然后用「i<=L」的掩码（简化：用一个比较器 per i）
    # ⚠️ 这会很贵（35 个比较器）。真实 891Q 用「barrel shifter」或「按轮固定」
    # 本脚本先按「经典 L 的固定值」算（验证逻辑用，不是最终电路）
    raise RuntimeError('见 bm_round_seq.py：按经典 L 值生成固定电路')


# ---- 简化：按「经典 L 值」生成每轮电路（每轮 L 是已知常量）----
def bm_round_fixed(r, info):
    """用经典日志的 L/m 值生成「该轮」的电路（L 当常量）。"""
    sigma = info['sigma']
    bval = info['b']
    B = info['B']
    m = info['m']
    L = info['L']

    bb = Builder(0)
    sig = [[bb.alloc() for _ in range(12)] for _ in range(N_SIG)]
    sig_old = [[bb.alloc() for _ in range(12)] for _ in range(N_SIG)]
    Bw = [[bb.alloc() for _ in range(12)] for _ in range(N_SIG)]
    syw = [[bb.alloc() for _ in range(12)] for _ in range(70)]
    bw = [bb.alloc() for _ in range(12)]
    Lw = [bb.alloc() for _ in range(NL)]
    mw = [bb.alloc() for _ in range(NM)]
    delta = [bb.alloc() for _ in range(12)]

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

    # 1. Δ（L 是常量，直接展开）
    for k in range(12):
        bb.cx(syw[r][k], delta[k])
    for i in range(1, L + 1):
        mul12_into(bb, sig[i], syw[r - i], delta)

    # 2. nz
    nz = or_fold(bb, delta)

    # 3. c2（L 是常量 → 直接算 2L <= r）
    c2_val = 1 if 2 * L <= r else 0
    if c2_val:
        c2 = bb.alloc()
        bb.ops.append(('XSET', c2, 1))
    else:
        c2 = bb.alloc()

    # 4. cond = nz & c2
    cond = bb.alloc()
    bb.ccx(nz, c2, cond)
    bb.free(nz)
    bb.free(c2)

    # 5. 保存旧 σ
    for i in range(N_SIG):
        for k in range(12):
            bb.cx(sig[i][k], sig_old[i][k])

    # 6. coef = (Δ × b^(-1)) & nz
    nz2 = or_fold(bb, delta)
    inv = [bb.alloc() for _ in range(12)]
    gf12_inv_clean(bb, bw, inv)
    coef = [bb.alloc() for _ in range(12)]
    mul12_into(bb, delta, inv, coef)
    masked = [bb.alloc() for _ in range(12)]
    for k in range(12):
        bb.ccx(coef[k], nz2, masked[k])
    bb.free(nz2)

    # 7. σ 更新
    for i in range(len(B)):
        j = i + m
        if j >= N_SIG:
            continue
        mul12_into(bb, masked, Bw[i], sig[j])

    # 8. 条件 B = sig_old、b = delta（PUSH_CONDITION，0 T）
    # 先算 d = b ^ Δ（条件外，12 CX 免费）
    dvec = [bb.alloc() for _ in range(12)]
    for k in range(12):
        bb.cx(bw[k], dvec[k])
        bb.cx(delta[k], dvec[k])
    # B 改成条件选择：B ^= cond·(B ^ σ_old)
    Bdiff=[]
    for i in range(N_SIG):
        row=[]
        for k in range(12):
            t=bb.alloc(); bb.cx(Bw[i][k], t); bb.cx(sig_old[i][k], t); row.append(t)
        Bdiff.append(row)
    # 用量子控制（cond 是量子位）—— push_cond 只接受经典位
    for i in range(N_SIG):
        for k in range(12):
            bb.ccx(cond, Bdiff[i][k], Bw[i][k])   # B ^= cond·(B ^ σ_old)
    for k in range(12):
        bb.ccx(cond, dvec[k], bw[k])              # b ^= cond·(b ^ Δ) = Δ when cond
    for w in dvec:
        bb.free(w)
    for row in Bdiff:
        for w in row:
            bb.free(w)

    # 9. L = (r+1) - L = (r+2) + ~L（2 的补码，真减法）
    Lp = [bb.alloc() for _ in range(NL)]
    for i in range(NL):
        bb.cx(Lw[i], Lp[i])
        bb.ops.append(('XSET', Lp[i], 1))          # Lp = ~L
    add_const_clean(bb, Lp, r + 2, NL)              # Lp = ~L + (r+2)
    for i in range(NL):
        d = bb.alloc()
        bb.cx(Lw[i], d)
        bb.cx(Lp[i], d)
        t = bb.alloc()
        bb.ccx(cond, d, t)
        bb.cx(t, Lw[i])
        bb.free(d); bb.free(t)
    for w in Lp:
        bb.free(w)

    # 10. m = cond ? 1 : m+1
    m1 = [bb.alloc() for _ in range(NM)]
    for i in range(NM):
        bb.cx(mw[i], m1[i])
    add_const_clean(bb, m1, 1, NM)
    for i in range(NM):
        t = bb.alloc()
        bb.cx(mw[i], t); bb.cx(m1[i], t); bb.cx(t, mw[i]); bb.free(t)   # m = m1
    for i in range(NM):
        target = 1 if i == 0 else 0
        dd = bb.alloc()
        bb.cx(m1[i], dd)
        if target:
            bb.ops.append(('XSET', dd, 1))
        u = bb.alloc()
        bb.ccx(cond, dd, u)
        bb.cx(u, mw[i])
        bb.free(dd); bb.free(u)
    for w in m1:
        bb.free(w)
    bb.free(cond)

    circ = km.Circuit('\n'.join(to_lines(bb.ops)))
    sim = km.Simulator(1); sim.clear_for_shot(); sim.do(circ)

    def rd(ws):
        v = 0
        for k in range(12):
            if sim.read_within_shot(km.q(ws[k]), 0):
                v |= 1 << k
        return v

    got = {
        'sig': [rd(sig[i]) for i in range(len(info['sigma_after']))],
        'L': sum((1 if sim.read_within_shot(km.q(Lw[i]), 0) else 0) << i for i in range(NL)),
        'm': sum((1 if sim.read_within_shot(km.q(mw[i]), 0) else 0) << i for i in range(NM)),
        'b': rd(bw),
        'B': [rd(Bw[i]) for i in range(len(info['B']))],
    }
    want = {
        'sig': info['sigma_after'], 'L': info['L_after'],
        'm': info['m_after'], 'b': info['b_after'],
    }
    st = circ.operation_statistics()
    return got, want, st.num_toffoli_like, circ.num_qubits


if __name__ == '__main__':
    print('=== 完整 1 轮 BM（10 步）===')
    print('  轮   σ    L   m   b   B      T       Q     判定')
    print('-' * 62)
    allok = True
    for r in range(0, 8):
        info = rounds[r]
        got, want, t, q = bm_round_fixed(r, info)
        ok_sig = got['sig'] == want['sig']
        ok_L = got['L'] == want['L']
        ok_m = got['m'] == want['m']
        ok_b = got['b'] == want['b']
        ok = ok_sig and ok_L and ok_m and ok_b
        allok &= ok
        marks = f'{"✓" if ok_sig else "✗"}{"✓" if ok_L else "✗"}{"✓" if ok_m else "✗"}{"✓" if ok_b else "✗"}'
        print(f'  {r:>2}  {marks}  {t:>7}{q:>7}   {"OK" if ok else "FAIL"}')
        if not ok:
            print(f'      got:  L={got["L"]} m={got["m"]} b={got["b"]:#x}')
            print(f'      want: L={want["L"]} m={want["m"]} b={want["b"]:#x}')
            if not ok_sig:
                print(f'      sig got={[hex(x) for x in got["sig"]]}')
                print(f'      sig want={[hex(x) for x in want["sig"]]}')
    print()
    print(f'⇒ {"全部通过（σ/L/m/b 4 个状态）" if allok else "有错"}')
