"""比特级数据流（不做符号表达式，只数「写入次数 / 是否回到原值」）。

对每个站点段：
  - 统计每个比特被「写」的次数（CX 目标、CCX 目标、SWAP）
  - 判断「段末是否回到段初的值」（用真实仿真对拍：写两个不同初值，看是否恢复）
"""
import sys, io, re, collections
import numpy as np
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km

QRE = re.compile(r'\bq(\d+)\b')

def load_lines(path):
    c = km.Circuit.from_file(open(path, 'rb'), format='kmb')
    buf = io.StringIO(); c.to_file(buf, format='kmx')
    return [l.strip() for l in buf.getvalue().split('\n')
            if l.strip() and not l.startswith(('REGISTER', 'APPEND'))]

def write_counts(lines, lo, hi):
    """每比特被写的次数"""
    cnt = collections.Counter()
    for i in range(lo, hi):
        p = lines[i].split()
        op = p[0]
        if op == 'CX': cnt[int(p[2][1:])] += 1
        elif op == 'CCX': cnt[int(p[3][1:])] += 1
        elif op == 'SWAP':
            cnt[int(p[1][1:])] += 1; cnt[int(p[2][1:])] += 1
    return cnt

def sim_segment(lines, lo, hi, watch, init):
    """用 kickmix 仿真：给定初值，跑完读到的新值。"""
    seg = '\n'.join(lines[lo:hi])
    c = km.Circuit(seg)
    sim = km.Simulator(batch_size=1, debug_print=False, seed=1)
    sim.use_same_registers_as(c)
    bits = [[bool(init.get(q, 0))] for q in sorted(watch)]
    sim.write_across_shots(km.array([km.q(q) for q in sorted(watch)]),
                           np.array(bits, dtype=bool))
    sim.do(c)
    out = {}
    for q in sorted(watch):
        out[q] = int(np.asarray(sim.read_across_shots(km.q(q)))[0])
    return out

if __name__ == '__main__':
    P = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/scan_1102/busya_out/dqi.kmb'
    lines = load_lines(P)
    sites = [56241351, 56983639, 57697854, 58375050, 59014682, 59616983,
             60181990, 60710030, 61200622, 61654205, 62071117, 62451279]
    print('12 个站点的「写入模式」分析')
    print()
    for s in sites[:3]:   # 先看 3 个
        watch = set()
        for i in range(s, s+40):
            for m in QRE.findall(lines[i]): watch.add(int(m))
        watch = sorted(watch)
        cnt = write_counts(lines, s, s+40)
        # 两次仿真：全 0 和全 1，看哪些比特「恢复到初值」
        r0 = sim_segment(lines, s, s+40, watch, {q: 0 for q in watch})
        r1 = sim_segment(lines, s, s+40, watch, {q: 1 for q in watch})
        restored = [q for q in watch if r0[q] == 0 and r1[q] == 1]
        print(f'站点 @{s}: {len(watch)} 比特')
        print(f'  写次数: ' + ', '.join(f'q{q}×{cnt[q]}' for q in watch if cnt[q]))
        print(f'  ⇒ 恢复到初值（scratch）: {restored}')
        changed = [q for q in watch if q not in restored]
        print(f'  ⇒ 未恢复（被改）: {changed}')
        print()
