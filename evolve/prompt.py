"""提示词与反馈构造。"""
import math
MASK = (1 << 64) - 1
def target(x):
    r = math.isqrt((1 << 130) // x)
    return (((r + 1) >> 1) & MASK) / 2**64

EXAMPLES = '\n'.join(f'  x={x}: 相位 {target(x):.12f}' for x in (1, 2, 3, 4, 7, 16, 100, 255))

SPEC = f"""任务：地址寄存器 q0..q7 存 x（0..255，必须原样保留），让 q11 上的相位等于 1/sqrt(x) 的小数部分。
目标值（单位：圈）：
{EXAMPLES}

评分：cost = 12 × (CCX 数 + 5.3 × Z_POW 数)，越低越好。
硬门槛：x=1..255 每个输入的相位误差必须 < 1e-6 圈。不过门槛的电路一律作废，cost 再低也没用。

可用算子（每行一个）：
  X qK                 翻转
  CX qA qB             A 加到 B
  CCX qA qB qC         A∧B 加到 C
  Z_POW qK <角度>      在 qK=1 上加 exp(2πi·角度)，角度是十进制小数
辅助位 q8..q11，函数结束必须回到 |0>。

正确的最小样板（x=2 那一条）：
```
X q0
CX q0 q1
CCX q0 q1 q11
Z_POW q11 0.707106781187
CCX q0 q1 q11
CX q0 q1
X q0
```
这段对 x=2 正确，对其它 x 无效，只是给你看格式。
"""

def build(state, gen, best_cost, best_err, fail_hint):
    return SPEC + f"""
当前最好：cost={best_cost:.1f}，最大误差 {best_err:.2e}
当前基因组代码：
```python
{state}
```
上一代的问题：{fail_hint}

请给出 cost 更低、且通过硬门槛的新版。只输出一个 python 代码块，含 PARAMS 和 build()，build() 返回字符串列表。
不要 docstring，不要注释，不要解释。"""
