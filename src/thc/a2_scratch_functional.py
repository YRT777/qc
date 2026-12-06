"""A2：invsqrt 的 40 个 scratch 比特「功能分组」实验。

方法（09 的 A2）：
  1. 电路切成 NSEG 段
  2. 跑 NX 个输入（含边界 x=1, 161, max）
  3. 记录每个 scratch 比特在每段的值
  4. 找「值序列完全相同」的比特对 → 可合并

如果找到 k 对 → Q 可降 k → 单题 +k/62
"""
import sys, io, collections
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

PATH = sys.argv[1] if len(sys.argv) > 1 else '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v14/invsqrt.kmb'
NSEG = 46
NX   = 64

c = km.Circuit.from_file(open(PATH,'rb'), format='kmb')
Q = c.num_qubits
buf = io.StringIO(); c.to_file(buf, format='kmx')
lines = [l for l in buf.getvalue().split('\n') if l and not l.startswith(('REGISTER','APPEND'))]
del buf
print(f'Q={Q}, 总 op={len(lines):,}, 段数={NSEG}, 输入数={NX}')

# 切段
segs = []
per = (len(lines) + NSEG - 1) // NSEG
for i in range(0, len(lines), per):
    segs.append(km.Circuit('\n'.join(lines[i:i+per])))
print(f'实切 {len(segs)} 段')

# x = q0..q21（22 bit），scratch = q22..q{Q-1}
NXBIT = 22
scratch = list(range(NXBIT, Q))
print(f'x 比特 {NXBIT} 个（q0..q{NXBIT-1}），scratch {len(scratch)} 个（q{NXBIT}..q{Q-1}）')

# 输入
MAX_X = 3133452
import random
rnd = random.Random(7)
xs = [1, 161, MAX_X, 2, 3, 4, 3133451, 2097152]
xs += [rnd.randrange(1, MAX_X+1) for _ in range(NX - len(xs))]
xs = xs[:NX]

sim = km.Simulator(1)
# 每条轨迹：scratch -> 每段的值（bit string）
traj = {q: [] for q in scratch}
first_read = None
for xi, x in enumerate(xs):
    sim.clear_for_shot()
    # 写 x（little-endian）
    for b in range(NXBIT):
        sim.write_within_shot(km.q(b), 0, (x >> b) & 1)
    per_seg = {q: [] for q in scratch}
    for s in segs:
        sim.do(s)
        for q in scratch:
            per_seg[q].append(1 if sim.read_within_shot(km.q(q), 0) else 0)
    for q in scratch:
        traj[q].append(tuple(per_seg[q]))
    if xi % 16 == 0:
        print(f'  {xi}/{NX} 输入完成')
print(f'完成 {NX} 个输入')

# 找「所有输入下值序列完全相同」的比特对
print()
print('=== 找「功能等价」的比特对（所有输入下值序列相同）===')
pairs = []
for i in range(len(scratch)):
    for j in range(i+1, len(scratch)):
        qi, qj = scratch[i], scratch[j]
        if traj[qi] == traj[qj]:
            pairs.append((qi, qj))
print(f'完全等价的比特对: {len(pairs)}')
for a,b in pairs[:10]:
    print(f'  q{a} ≡ q{b}')

# 退一步：找「每段的值都相同」但允许个别输入不同的（近似等价）
print()
print('=== 近似等价（≥95% 的 (输入,段) 位置相同）===')
near = []
for i in range(len(scratch)):
    for j in range(i+1, len(scratch)):
        qi, qj = scratch[i], scratch[j]
        same = 0; tot = 0
        for t1, t2 in zip(traj[qi], traj[qj]):
            for a,b in zip(t1,t2):
                tot += 1
                if a==b: same += 1
        r = same/tot
        if r >= 0.95:
            near.append((r, qi, qj))
near.sort(reverse=True)
print(f'≥95% 相同的对: {len(near)}')
for r,a,b in near[:12]:
    print(f'  q{a} ~ q{b}: {r*100:.1f}% 相同')
