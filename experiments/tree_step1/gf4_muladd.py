"""Step 1：实现 GF(2^4) 乘加（HMR 清临时版），对齐 docs/59 的 T=16 / Q=16 / 256 真值。

GF(2^4)：p(x) = x^4 + x + 1 = 0b10011
乘法：schoolbook 16 个 AND（CCX）+ 模约简（x^4 = x+1 的反馈，7 个 CX）
乘加：算完 c 后 CX 到输出 F，再用 HMR 清临时（0 T）
"""
import sys, itertools
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

# ---------- 真值 ----------
def gf4_mul(a, b):
    p = 0
    for i in range(4):
        if (b >> i) & 1:
            p ^= a << i
    # 模 x^4 + x + 1
    for i in range(6, 3, -1):
        if (p >> i) & 1:
            p ^= (0b10011) << (i - 4)
    return p & 0xF

# ---------- 电路构造 ----------
# q0..q3 = a, q4..q7 = b, q8..q11 = 累加器 F, q12..q15 = 临时（部分积高次）
# schoolbook: 对每对 (a_i, b_j)，AND 后累加到 p[i+j]
# 为了「可逆 + HMR 清临时」，把 16 个 AND 放到临时 t[i][j]，再 CX 到正确位置
lines = []

# 用 4 个临时字（每行 4 个 AND 放同一个临时有点挤），按 59 的「8 HMR」→ 用 8 个临时
# 约定：q12..q19 = 8 个临时（每个装 2 个 AND 的结果，用 CX 分开时刻）
# 更简单：直接「就地 XOR 到 F 的高位」不行（因为 F 要保留），所以先算到临时再搬

# 简化方案：对每个 (i,j)，t = a_i AND b_j（1 CCX），然后 XOR 进 p[i+j]（1 CX）
# 但 CCX 的目标必须能「清」→ 用 HMR 清 t
# 为了 8 个临时复用，按 i 分组：4 个 j 一组 → 同时最多 4 个临时活着
# 59 说 8 HMR，我们用 8 个临时（i+j 的奇偶分两组，各 4 个）

# 实际做法（最简单且可验证）：每个 AND 用自己的临时，共 16 个临时 → 16 HMR
# 但 59 说 8 HMR。差别在于「部分积」可以两两合并。
# 先做最直白的版本（16 CCX + 16 CX + 16 HMR），验证真值，再优化到 8 HMR。

TMP = list(range(12, 28))   # 16 个临时
lines.append(f'# q0..q3=a, q4..q7=b, q8..q11=F, q12..q27=tmp(16)')

idx = 0
for i in range(4):
    for j in range(4):
        t = TMP[idx]; idx += 1
        # t ^= a_i AND b_j
        lines.append(f'CCX q{i} q{4+j} q{t}')
        # p[i+j] ^= t  —— 但 p[i+j] 若 >= 4 要反馈
        k = i + j
        if k < 4:
            lines.append(f'CX q{t} q{8+k}')
        else:
            # x^k = x^(k-4) * x^4 = x^(k-4) * (x+1) = x^(k-3) + x^(k-4)
            lo = k - 4
            lines.append(f'CX q{t} q{8+lo}')        # *1
            if lo + 1 < 4:
                lines.append(f'CX q{t} q{8+lo+1}')  # *x
            else:
                # 再反馈一次（k-3 >= 4 的情况，k<=6 时不会发生）
                lines.append(f'CX q{t} q{8+lo}')

# HMR 清临时
for t in TMP:
    lines.append(f'HMR q{t} b0')

circ = km.Circuit('\n'.join(lines))
print(f'电路行数 = {len(lines)}')
print(f'Q = {circ.num_qubits}')
st = circ.operation_statistics()
print(f'T (toffoli_like) = {st.num_toffoli_like}')
print(f'预期（59）：23 行 mul4，T=16，Q=16；乘加 35 行，T=16')

# ---------- 验证真值 ----------
sim = km.Simulator(1)
ok = 0; bad = 0
for a in range(16):
    for b in range(16):
        sim.clear_for_shot()
        for i in range(4):
            sim.write_within_shot(km.q(i), 0, (a >> i) & 1)
            sim.write_within_shot(km.q(4+i), 0, (b >> i) & 1)
        for i in range(4):
            sim.write_within_shot(km.q(8+i), 0, 0)
        sim.do(circ)
        got = sum((1 if sim.read_within_shot(km.q(8+i), 0) else 0) << i for i in range(4))
        want = gf4_mul(a, b)
        if got == want: ok += 1
        else:
            bad += 1
            if bad <= 3:
                print(f'  错: a={a} b={b} got={got} want={want}')
print(f'\n真值: {ok}/256 通过, {bad} 错')
