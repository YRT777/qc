"""打标归因：让生成器自己在原语前后打 INFO_TAG，再流式数标签之间的算子。

产物不是一次性测量，而是一张「每个原语单次多少钱」的单价表 +
「每类原语占总量多少」的构成表。

用法：
  python3 src/price_atlas.py ref        # 参考解码器（EEA 路线）
  python3 src/price_atlas.py ref 70 4095
"""
import collections
import re
import sys

sys.path.insert(0, 'data/raw/verifiers/dqi')
sys.path.insert(0, 'data/raw/verifiers/invsqrt')

import kickmix as km
import dqi_reference_circuit as R

PRIMS = [
    'ixor_gf2_mul', 'init_gf2_mul', 'del_gf2_mul',
    'init_gf2_inverse', 'del_gf2_inverse',
    'ixor_gf2_div', 'init_gf2_div_with_scaffold', 'del_gf2_div_with_scaffold',
    'init_lookup', 'init_and', 'del_and', 'gf2_iadd',
]

CALLS = collections.Counter()


def _make(name, orig):
    """工坊函数：把 name 与 orig 绑死在闭包里，避免循环变量晚绑定。"""

    def f(self, *a, **kw):
        CALLS[name] += 1
        self.mark(name + '_B')
        try:
            return orig(self, *a, **kw)
        finally:
            self.mark(name + '_E')

    f.__name__ = name
    return f


def install():
    """在原语前后插 mark，让生成的电路自带 INFO_TAG。"""
    for name in PRIMS:
        if not hasattr(km.CircuitBuilder, name):
            continue
        setattr(km.CircuitBuilder, name, _make(name, getattr(km.CircuitBuilder, name)))


def attribute(path):
    """流式数标签之间各算子的数量，只记最内层，避免嵌套重复计。"""
    tag = re.compile(r'^INFO_TAG\s+"?(?:@(enter|exit):)?([A-Za-z0-9_]+)"?')
    op = re.compile(r'^([A-Z_]+)')
    stack = []
    cnt = collections.defaultdict(collections.Counter)
    for line in open(path, errors='replace'):
        m = tag.match(line)
        if m:
            kind, name = m.group(1), m.group(2)
            if kind == 'enter' or name.endswith('_B'):
                stack.append(name[:-2] if name.endswith('_B') else name)
            elif kind == 'exit' or name.endswith('_E'):
                base = name[:-2] if name.endswith('_E') else name
                while stack and stack[-1] != base:
                    stack.pop()
                if stack:
                    stack.pop()
            continue
        m = op.match(line)
        if m and stack:
            cnt[stack[-1]][m.group(1)] += 1
    return cnt


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'ref'
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 70
    m_ = int(sys.argv[3]) if len(sys.argv) > 3 else 4095

    install()
    c = R.build_reference_circuit(m_, n, 12)
    out = '/tmp/ref_marks.kmx'
    c.to_file(out)
    print('已建电路并打标：Q=%d  写到 %s' % (c.num_qubits, out))

    cnt = attribute(out)
    st = c.operation_statistics()
    total_ccx = st.num_toffoli_like
    print('电路总 Toffoli %d' % total_ccx)
    print('%-28s %8s %6s %8s %8s' % ('原语', '调用', 'CCX', 'CCX/次', '占总量'))
    rows = []
    for name, c2 in cnt.items():
        calls = CALLS.get(name, 0)
        ccx = c2.get('CCX', 0)
        rows.append((ccx, name, calls, ccx / max(calls, 1)))
    rows.sort(reverse=True)
    for ccx, name, calls, per in rows[:12]:
        print('%-28s %8d %6d %8.1f %7.2f%%' % (name, calls, ccx, per, 100.0 * ccx / max(total_ccx, 1)))
