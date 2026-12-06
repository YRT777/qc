"""trace_kmb.py —— 自己写的 Python 电路解释器，能在每个 INFO_TAG 处 dump 所有 wire 的值。

只跟踪 X 基的值（忽略 R 的相位），因为电路是 XOR/AND 结构：
  X q      → v[q] ^= 1
  CX a b   → v[b] ^= v[a]
  CCX a b t→ v[t] ^= v[a] & v[b]
  SWAP a b → v[a], v[b] = v[b], v[a]
  CZ       → 无关（X 基不变）
  R q      → 忽略（不改 X 基值）
  HMR      → 忽略（会破坏，但我们只在「无 HMR」的段用）
  BIT_*    → 忽略（经典比特，另处理）

用途：在 INFO_TAG 处快照，看「哪些 wire 装什么数据」→ 破解 Syed 的 in-place 和 sweep。
"""
import sys, io, re, json
KICK = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'
sys.path.insert(0, KICK)
import kickmix as km


def load_kmx_lines(path):
    c = km.Circuit.from_file(open(path, 'rb'), format='kmb')
    buf = io.StringIO()
    c.to_file(buf, format='kmx')
    text = buf.getvalue()
    del buf
    return c.num_qubits, text.split('\n')


def trace(path, snapshot_at_tags=True, max_ops=None, input_bits=None, verbose=True, only_tags=None):
    """跑电路，在 INFO_TAG 处 dump。

    input_bits: dict {wire: 0/1}，初始值（默认全 0）
    only_tags:  只存「tag 里包含这些子串」的快照（省内存，避免 OOM）
    返回 [(tag, {wire: val})] 的快照列表（只存非零 wire）
    """
    Q, lines = load_kmx_lines(path)
    v = [0] * Q
    if input_bits:
        for w, b in input_bits.items():
            v[w] = b

    snaps = []
    cur_tag = None
    n_ops = 0
    qnum = re.compile(r'q(\d+)')

    for ln in lines:
        if not ln:
            continue
        if ln.startswith('INFO_TAG'):
            if snapshot_at_tags and cur_tag is not None:
                if only_tags is None or any(k in cur_tag for k in only_tags):
                    nz = {w: x for w, x in enumerate(v) if x}
                    snaps.append((cur_tag, nz))
            m = re.search(r'"([^"]*)"', ln)
            cur_tag = m.group(1) if m else '?'
            continue
        if ln.startswith(('REGISTER', 'APPEND', 'BIT_COUNT', 'NUM_', 'PUSH_CONDITION', 'POP_CONDITION')):
            continue

        parts = ln.split(' ')
        op = parts[0]
        if op in ('CX', 'SWAP', 'CCX'):
            nums = [int(x[1:]) for x in parts[1:] if x.startswith('q')]
            if op == 'CX' and len(nums) >= 2:
                v[nums[1]] ^= v[nums[0]]
            elif op == 'SWAP' and len(nums) >= 2:
                v[nums[0]], v[nums[1]] = v[nums[1]], v[nums[0]]
            elif op == 'CCX' and len(nums) >= 3:
                v[nums[2]] ^= v[nums[0]] & v[nums[1]]
        elif op == 'X':
            if parts[1].startswith('q'):
                v[int(parts[1][1:])] ^= 1
        elif op in ('Z', 'CZ', 'CCZ', 'NEG', 'R', 'HMR', 'OXOR', 'BIT_INVERT', 'BIT_STORE0', 'BIT_STORE1'):
            pass      # 不改 X 基值
        else:
            pass

        n_ops += 1
        if max_ops and n_ops >= max_ops:
            break

    if snapshot_at_tags and cur_tag is not None:
        if only_tags is None or any(k in cur_tag for k in only_tags):
            nz = {w: x for w, x in enumerate(v) if x}
            snaps.append((cur_tag, nz))

    if verbose:
        print(f'Q={Q}, 跑的 op={n_ops:,}, 快照={len(snaps)} 个')
    return snaps


if __name__ == '__main__':
    PATH = '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v11_final/dqi.kmb'
    snaps = trace(PATH, max_ops=2_000_000)
    print()
    print('=== 前 8 个快照的非零 wire 数 ===')
    for tag, nz in snaps[:8]:
        print(f'  {tag}: {len(nz)} 个非零')
        ws = sorted(nz)[:15]
        print(f'     前 15 个: {ws}')
