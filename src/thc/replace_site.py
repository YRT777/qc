"""整段替换验证：把站点段换成 5 T 模板，比较「替换前后」的真值表（flag + scratch）。

步骤：
1) 读原段，用 2048 种输入仿真，记录 (flag, scratch) 输出
2) 用模板替换，仿真，记录输出
3) 比较
"""
import sys, re, numpy as np
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/src/thc')
from flow import load_lines
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km

SITE = 56241351
INPUTS = [786, 787, 788, 789, 790, 791]    # 翻转测试找出的 6 个输入
FLAG = 867
SCRATCH = [787, 789, 791, 854, 866, 886]

def sim_orig(lines, watch):
    c = km.Circuit('\n'.join(lines[SITE:SITE+40]))
    n = len(watch); B = 1 << n
    sim = km.Simulator(batch_size=B, debug_print=False, seed=1)
    sim.use_same_registers_as(c)
    vals = np.zeros((n, B), dtype=bool)
    for b in range(B):
        for j in range(n): vals[j, b] = (b >> j) & 1
    sim.write_across_shots(km.array([km.q(q) for q in watch]), vals)
    sim.do(c)
    out = {q: np.asarray(sim.read_across_shots(km.q(q))).astype(int) for q in watch}
    return out, vals

if __name__ == '__main__':
    lines = load_lines('data/raw/public_parts/scan_1102/busya_out/dqi.kmb')
    QRE = re.compile(r'\bq(\d+)\b')
    watch = set()
    for i in range(SITE, SITE+40):
        for m in QRE.findall(lines[i]): watch.add(int(m))
    watch = sorted(watch)
    print(f'站点 @{SITE}, watch={watch}')
    out, vals = sim_orig(lines, watch)
    idx = {q:j for j,q in enumerate(watch)}
    # flag 的表达式（用真值表）
    f = out[FLAG]
    exp_and = np.all([vals[idx[q]] for q in INPUTS], axis=0).astype(int)
    print(f'flag == AND(INPUTS)? {bool((f == exp_and).all())}（{int((f==exp_and).sum())}/{len(f)}）')
    print()
    # scratch 在「flag 分支」的恢复
    print('原段的 scratch 恢复率:')
    for q in SCRATCH:
        print(f'  q{q}: {np.mean(out[q]==vals[idx[q]])*100:.1f}%')
    print()
    print('⇒ 若 flag == AND 且 scratch 恢复，就能直接替换')
