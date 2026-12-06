"""Step 4d：电路验证 BM 的 discrepancy 计算（Δ = S_r ^ Σ σ_i × S_{r-i}）。

用 bm_reference.json 的第 1、2 轮真实数据，逐位对比。
这是「乘法器进入 BM 上下文」的第一个验证。
"""
import sys, json
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1')
from gf12_mul import Builder, mul12_into
import kickmix as km

REF = '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1/bm_reference.json'
d = json.load(open(REF))
syn = d['syndrome']
rounds = d['rounds']


def build_delta(b, sigma_wires, syn_wires, delta_wires, r, L):
    """delta = S_r ^ Σ_{i=1}^{L} sigma_i × S_{r-i}"""
    # 初始 delta = S_r
    for i in range(12):
        b.cx(syn_wires[r][i], delta_wires[i])
    # 累加
    for i in range(1, L + 1):
        mul12_into(b, sigma_wires[i], syn_wires[r - i], delta_wires)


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


def test_round(r):
    """用第 r 轮的「输入 sigma」算 delta，和日志的 delta 对比。"""
    L = rounds[r]['L']
    sigma = rounds[r]['sigma']          # 第 r 轮「开始时」的 sigma
    want = rounds[r]['delta']

    # wire 规划：
    #   q0..q419     sigma[0..34]（每个 12 位）
    #   q420..q1259  syn[0..69]
    #   q1260..q1271 delta
    N_SIG = 35
    b = Builder(0)
    sig_w = [[b.alloc() for _ in range(12)] for _ in range(N_SIG)]
    syn_w = [[b.alloc() for _ in range(12)] for _ in range(70)]
    delta_w = [b.alloc() for _ in range(12)]

    # 初始化输入
    for i in range(len(sigma)):
        for k in range(12):
            if (sigma[i] >> k) & 1:
                b.ops.append(('XSET', sig_w[i][k], 1))
    for j in range(70):
        for k in range(12):
            if (syn[j] >> k) & 1:
                b.ops.append(('XSET', syn_w[j][k], 1))

    build_delta(b, sig_w, syn_w, delta_w, r, L)

    circ = km.Circuit('\n'.join(to_lines(b.ops)))
    sim = km.Simulator(1)
    sim.clear_for_shot()
    sim.do(circ)
    got = sum((1 if sim.read_within_shot(km.q(delta_w[k]), 0) else 0) << k for k in range(12))
    st = circ.operation_statistics()
    return got, want, st.num_toffoli_like, circ.num_qubits


print('=== 电路 BM 的 discrepancy 验证 ===')
print('  轮   L  乘加      期望Δ      电路Δ      T     Q  判定')
print('-' * 60)
allok = True
for r in range(0, 8):
    L = rounds[r]['L']
    got, want, t, q = test_round(r)
    ok = got == want
    allok &= ok
    print(f'{r:>3}{L:>3}{L:>5}{want:>10x}{got:>10x}{t:>7}{q:>6}  {"✓" if ok else "✗"}')

print()
print(f'⇒ {"全部通过" if allok else "有错"}（前 8 轮）')
print(f'  注：L=0 时不用乘法，T=0；L=1 时 1 次乘加，T=81；L=2 时 T=162 ...')
