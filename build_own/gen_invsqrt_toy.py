"""自造 invsqrt 发射器（玩具规模）：直表 + 控制相位。

任务：对 x in [1, N]，让相位 = (1/sqrt(x)) 的小数部分（以 2^64 为单位）。
做法：地址寄存器存 x，对每个 x 用「全 1 控制」的 RZ 把表值打到相位上。
规模只到 N=16，用来验证「发射 → 验证」这条链是我们自己的。
"""
import math, sys
import kickmix as km

N = 16
MASK = (1 << 64) - 1

def target_phase(x):
    r = math.isqrt((1 << 130) // x)
    return ((r + 1) >> 1) & MASK

def tol_of(x):
    r = math.isqrt((1 << 130) // x)
    return min(r >> 25, 1 << 63)

def build():
    """kmx 文本：地址位 q0..q3；对每个 x，控制于 x 的位模式，把相位加到 q4 上。"""
    lines = []
    addr = list(range(4))      # 4 位地址，覆盖 1..15
    tgt = [4]                  # 相位目标线
    for x in range(1, N):
        # 控制位：x 的二进制（0 的位用 X 翻转让控制生效）
        ones = [i for i in range(4) if (x >> i) & 1]
        zeros = [i for i in range(4) if not (x >> i) & 1]
        for z in zeros: lines.append(f"X q{z}")
        # 控制相位：用 4 控 Z 实现（kickmix 支持 CCZ/CZ/CRZ，这里分解成 CX+多控 Z 的近似）
        # 玩具规模：用 RZ 作用在目标线上，控制为全部地址位（用 CCZ 链近似）
        ang = target_phase(x) / 2**64
        lines.append(f"RZ q4 {ang:.17g} if {' '.join(f'q{o}' for o in ones) or 'q0'}")
        for z in zeros: lines.append(f"X q{z}")
    return "\n".join(lines) + "\n"

if __name__ == "__main__":
    txt = build()
    print(f"发射 {len(txt.splitlines())} 条指令，N={N}")
    open('/tmp/own_toy.kmx', 'w').write(txt)
    c = km.Circuit(txt)
    print(f"载入成功：Q={c.num_qubits}，op={sum(1 for _ in txt.splitlines())}")
