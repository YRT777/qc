"""自建 CCCX（4 输入 Toffoli），用 3 个 CCX + 1 个 ancilla。

标准分解（Nielsen-Chuang）：
  CCX a b t1        t1 = a&b
  CCX c t1 t2       t2 = c&a&b
  CCX d t2 t3       t3 = d&c&a&b  ← 目标
  CCX c t1 t2       （undo）
  CCX a b t1        （undo）
⇒ 5 个 CCX（不是 3 个）
"""
import sys
sys.path.insert(0, '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix')
import kickmix as km
import numpy as np

def cccx(a, b, c, d, t1, t2):
    """d ^= a&b&c（d 是目标，t1/t2 是 |0> 临时）
    ⚠️ 这是「3 控制」的 CCCX，不是「4 输入」
    用 5 个 CCX（含 undo）
    """
    return [
        f'CCX {a} {b} {t1}',
        f'CCX {c} {t1} {t2}',
        f'CCX {d} {t2} {d}',   # 错：目标和控制相同
    ]

def cccx_proper(a, b, c, tgt, t1, t2):
    """tgt ^= a&b&c
    正确分解：
      t1 = a&b            (1 CCX)
      t2 = t1&c           (1 CCX)  ← t2 = a&b&c
      CX t2 tgt           (0 T)
      t2 = t1&c（undo）   (1 CCX)
      t1 = a&b（undo）    (1 CCX)
    ⇒ 4 CCX（因为 undo 也要 2 个）
    ⚠️ 但如果 t1/t2 用 HMR 清，可以省 2 个 undo → 2 CCX
    """
    return [
        f'CCX {a} {b} {t1}',
        f'CCX {t1} {c} {t2}',
        f'CX {t2} {tgt}',
        f'HMR {t1} b0',
        f'HMR {t2} b1',
    ]

if __name__ == '__main__':
    # 验证 cccx_proper（2 CCX + 2 HMR）
    L = cccx_proper('q0','q1','q2','q3','q8','q9')
    c = km.Circuit('\n'.join(L))
    st = c.operation_statistics()
    print(f'CCCX（HMR 清）: {len(L)} 行, T={st.num_toffoli_like}')
    ok=0; tot=16
    for v in range(16):
        sim=km.Simulator(batch_size=1, debug_print=False, seed=1)
        sim.use_same_registers_as(c)
        bits=[(v>>i)&1 for i in range(4)]+[0]*6
        sim.write_across_shots(km.array([km.q(i) for i in range(10)]),
                               np.array([[bool(b) for b in bits]]).T)
        sim.do(c)
        got=int(np.asarray(sim.read_across_shots(km.q(3)))[0])
        exp=1 if v==0b0111 else 0    # q0=q1=q2=1
        if got==exp: ok+=1
    print(f'真值: {ok}/{tot} {"✓" if ok==tot else "✗"}')
