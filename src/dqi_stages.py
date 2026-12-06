"""T1：dqi 生成器的逐阶段画像（T + 局部 Q 峰值）。

玩具金标准：README 的 9 个阶段 Toffoli 必须复现：
  bm 141,071 / monicize 1,583 / omega 15,246 / euclid 44,470 / sweep 92,552
  euclid_inv 44,470 / omega_restore 15,246 / unmonicize 1,583 / reverse 86,176
"""
import sys, json, collections

ROOT = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo'
TASK = ROOT + '/tasks/dqi-reed-solomon/circuits/discovered'
sys.path.insert(0, TASK)
sys.path.insert(0, ROOT)

GOLD = {
    'bm': 141071, 'monicize': 1583, 'omega': 15246, 'euclid': 44470,
    'sweep': 92552, 'euclid_inv': 44470, 'omega_restore': 15246,
    'unmonicize': 1583, 'reverse': 86176,
}


def main():
    import circuit as C
    b, total = C.build()
    s = b.phase_summary()

    phases = s['phases'] if isinstance(s, dict) and 'phases' in s else s
    agg = collections.Counter()
    peak = collections.Counter()
    for rec in phases:
        name = rec['name']
        top = name.split('/')[0]
        agg[top] += rec.get('toffoli', 0)
        peak[top] = max(peak[top], rec.get('peak', 0))

    print(f"总 Toffoli = {total:,}（认证 442,397）")
    print(f"全局 peak_qubits = {s.get('peak_qubits') if isinstance(s, dict) else '?'}"
          f"  落在阶段 {s.get('peak_phase') if isinstance(s, dict) else '?'}")
    print()
    print(f"{'阶段':<16}{'T(实测)':>10}{'T(README)':>11}{'差':>7}{'占比':>8}{'局部峰值':>9}")
    ok = True
    for k in GOLD:
        got = agg.get(k, 0)
        want = GOLD[k]
        d = got - want
        if d != 0:
            ok = False
        print(f"  {k:<14}{got:>10,}{want:>11,}{d:>7,}{got/total*100:>7.1f}%{peak[k]:>9}")
    other = {k: v for k, v in agg.items() if k not in GOLD}
    for k, v in sorted(other.items(), key=lambda x: -x[1]):
        if v:
            print(f"  {k:<14}{v:>10,}{'—':>11}{'':>7}{v/total*100:>7.1f}%{peak[k]:>9}")
    print()
    print("✅ 金标准通过：9 个阶段全部吻合" if ok else "❌ 与 README 不符，工具不可信")


if __name__ == '__main__':
    main()
