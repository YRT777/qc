"""Step 4f：扩展 Builder —— 支持经典比特、条件块、经典门。

kickmix 的语法：
    PUSH_CONDITION if b0
    ...（条件内的量子门）
    POP_CONDITION

经典比特操作：
    BIT_STORE0 b0 if b1     （b0 = 0 when b1）
    BIT_STORE1 b0 if b1     （b0 = 1 when b1）
    BIT_INVERT b0           （b0 ^= 1）
    BIT_INVERT b0 if b1     （b0 ^= b1）

新增接口：
    b.alloc_bit()            → 分配一个经典比特
    b.push_cond(bit)         → 进入条件块
    b.pop_cond()             → 退出
    b.bit_store(bit, val, cond=None)
    b.bit_invert(bit, cond=None)
    b.hmr(q, bit)            → 测量到经典比特（已有的 free 用的是丢弃，这里显式）
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/experiments/tree_step1')
from gf12_mul import Builder as BaseBuilder, mul12_into, gf12_mul_ref
import kickmix as km


class Builder2(BaseBuilder):
    """在 Builder 基础上加「经典比特 + 条件块」。"""

    def __init__(self, n_qubits_init):
        super().__init__(n_qubits_init)
        self.next_bit = 0
        self.cond_stack = []
        self.peak_bit = 0

    # ---- 经典比特 ----
    def alloc_bit(self):
        w = self.next_bit
        self.next_bit += 1
        self.peak_bit = max(self.peak_bit, self.next_bit)
        return w

    # ---- 条件块 ----
    def push_cond(self, bit):
        self.cond_stack.append(bit)
        self.ops.append(('PUSH_COND', bit))

    def pop_cond(self):
        self.cond_stack.pop()
        self.ops.append(('POP_COND',))

    # ---- 经典门 ----
    def bit_store(self, dst, val, cond=None):
        self.ops.append(('BIT_STORE', dst, val, cond))

    def bit_invert(self, dst, cond=None):
        self.ops.append(('BIT_INVERT', dst, cond))

    # ---- 测量到指定 bit（free 的「丢弃」版本用 0 号占位） ----
    def hmr(self, q, bit=None):
        self.ops.append(('HMR', q, bit))


def to_lines(ops):
    out = []
    for op in ops:
        k = op[0]
        if k == 'XSET':
            if op[2]:
                out.append(f'X q{op[1]}')
        elif k == 'CCX':
            out.append(f'CCX q{op[1]} q{op[2]} q{op[3]}')
        elif k == 'CX':
            out.append(f'CX q{op[1]} q{op[2]}')
        elif k == 'HMR':
            bit = op[2] if len(op) > 2 and op[2] is not None else 0
            out.append(f'HMR q{op[1]} b{bit}')
        elif k == 'PUSH_COND':
            out.append(f'PUSH_CONDITION if b{op[1]}')
        elif k == 'POP_COND':
            out.append('POP_CONDITION')
        elif k == 'BIT_STORE':
            dst, val, cond = op[1], op[2], op[3]
            base = f'BIT_STORE{val} b{dst}'
            out.append(f'{base} if b{cond}' if cond is not None else base)
        elif k == 'BIT_INVERT':
            dst, cond = op[1], op[2]
            base = f'BIT_INVERT b{dst}'
            out.append(f'{base} if b{cond}' if cond is not None else base)
        else:
            raise ValueError(f'unknown op {op}')
    return out


if __name__ == '__main__':
    print('=== 测试 1：条件 X（b0=0 不翻，b0=1 翻）===')
    for b0 in (0, 1):
        bb = Builder2(2)
        bit0 = bb.alloc_bit()       # b0
        # 经典比特 b0 是输入，用「外部写入」——这里用 X 模拟不了
        # 简化：用 HMR 产生一个随机比特不可控，所以用「b0 由外部设」的方式
        # kickmix 的 write_within_shot 可以写 bit
        bb.push_cond(bit0)
        bb.ops.append(('XSET', 0, 1))
        bb.pop_cond()
        circ = km.Circuit('\n'.join(to_lines(bb.ops)))
        sim = km.Simulator(1)
        sim.clear_for_shot()
        sim.write_within_shot(km.b(bit0), 0, b0)
        sim.do(circ)
        v = sim.read_within_shot(km.q(0), 0)
        print(f'  b0={b0} → q0={v}（期望 {b0}）')

    print()
    print('=== 测试 2：BIT_STORE1（无条件置 1）===')
    bb = Builder2(2)
    bit0 = bb.alloc_bit()
    bb.bit_store(bit0, 1)
    circ = km.Circuit('\n'.join(to_lines(bb.ops)))
    sim = km.Simulator(1); sim.clear_for_shot(); sim.do(circ)
    print(f'  b0 = {sim.read_within_shot(km.b(bit0), 0)}（期望 True）')

    print()
    print('=== 测试 3：条件 BIT_STORE（b1=1 时 b0=1）===')
    for b1 in (0, 1):
        bb = Builder2(2)
        bit0 = bb.alloc_bit(); bit1 = bb.alloc_bit()
        bb.bit_store(bit0, 1, cond=bit1)
        circ = km.Circuit('\n'.join(to_lines(bb.ops)))
        sim = km.Simulator(1); sim.clear_for_shot()
        sim.write_within_shot(km.b(bit1), 0, b1)
        sim.do(circ)
        v = sim.read_within_shot(km.b(bit0), 0)
        print(f'  b1={b1} → b0={v}（期望 {b1}）')
