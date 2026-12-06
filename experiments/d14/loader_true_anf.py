"""测 loader 真实实现的函数：全 2048 地址仿真，读 r1..r5，算 40 个输出位的 ANF。"""
import sys
import numpy as np
import kickmix as km

PATH = '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v29/dfthcsos/angle_k_0.kmb'
NA = 11
NT = 1 << NA

c = km.Circuit.from_file(PATH)
addr = c.register_data['selection']
words = [c.register_data[f'word_{j}'] for j in range(5)]
print(f'Q={c.num_qubits}  addr={len(addr)} 位  words={[len(w) for w in words]}')

xs = np.arange(NT, dtype=np.uint64)
bits = ((xs[None, :] >> np.arange(len(addr), dtype=np.uint64)[:, None]) & 1) == 1

sim = km.Simulator(batch_size=NT, debug_print=False, counting_operations=False, seed=0)
sim.clear_for_shot()
sim.write_across_shots(addr, bits)
sim.do(c)
out = np.zeros((NT, 40), dtype=np.uint8)
for k, w in enumerate(words):
    v = sim.read_across_shots(w)          # (8, NT) 位宽优先
    for b in range(8):
        out[:, 8 * k + b] = v[b].astype(np.uint8)
print('仿真完成，输出形状', out.shape)


def anf(f, n=NA):
    a = np.array(f, dtype=np.uint8, copy=True)
    for i in range(n):
        step = 1 << i
        for s in range(0, 1 << n, step * 2):
            a[s + step:s + 2 * step] ^= a[s:s + step]
    return a


tot = {}
per_deg = {}
for j in range(40):
    co = anf(out[:, j])
    d = {}
    for m, v in enumerate(co):
        if v:
            d[bin(m).count('1')] = d.get(bin(m).count('1'), 0) + 1
    per_deg[j] = d
    for k2, v in d.items():
        tot[k2] = tot.get(k2, 0) + v

print('\n40 个输出位的 ANF 单项式总分布:', dict(sorted(tot.items())))
ccx_model = sum((deg - 1) * n for deg, n in tot.items() if deg >= 2)
print(f'⇒ 按「d 次单项式要 d-1 个 CCX」估算: {ccx_model}')
print(f'   实际 loader 用了 292 个 CCX')
print(f'⇒ 若估算 >> 292，说明估算模型太粗（没算下标量乘/共享）')
