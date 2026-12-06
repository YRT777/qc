"""loader 的树剪枝下界：在 11 位地址树上，用 don't-care 补全让子树一致，最少需要多少 AND。

DP：Cost(S) = 0 若 S 内所有约束行的数据相同（或 S 空）
           = 1 + min over bits [Cost(S0) + Cost(S1)]
其中 S0/S1 是按该位分半后落在两边的约束行（don't-care 行不产生约束）。
"""
import numpy as np
import functools, sys

z = np.load('/Users/yurentao/Documents/分析/kaggle/QC/submissions/v29/dfthcsos/submission.npz',
            allow_pickle=True)
W = z['angle_words']
N, COLS = W.shape
NA = 11

def cost_for(loader, order):
    """order: 长度 11 的位序（先用的位在前）。返回最少 AND 数。"""
    cols = range(5 * loader, 5 * loader + 5)
    # 每行的 40 bit 打包成一个整数
    data = []
    for a in range(N):
        v = 0
        for i, c in enumerate(cols):
            v |= int(W[a, c]) << (8 * i)
        data.append(v)
    data = np.array(data, dtype=np.uint64)

    calls = [0]
    def rec(items, depth):
        calls[0] += 1
        d = data[items]
        if len(items) <= 1 or (d == d[0]).all():
            return 0
        if depth >= NA:
            return 0            # 理论上不会走到：同一地址只剩一行
        b = order[depth]
        nz = ((items >> b) & 1) == 1
        l, r = items[~nz], items[nz]
        return 1 + rec(l, depth + 1) + rec(r, depth + 1)

    items = np.arange(N)
    import sys as _s
    _s.setrecursionlimit(10000)
    c = rec(items, 0)
    return c, calls[0]

if __name__ == '__main__':
    orders = {
        'MSB 优先 (10→0)': list(range(NA - 1, -1, -1)),
        'LSB 优先 (0→10)': list(range(NA)),
    }
    for name, order in orders.items():
        tot = 0
        for loader in range(3):
            c, calls = cost_for(loader, order)
            tot += c
            print(f'  {name}  loader {loader}: 最少 AND = {c}   (节点 {calls})')
        print(f'  {name}  前 3 个 loader 合计 {tot}（实际 3 个约占 807）\n')
