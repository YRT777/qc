"""chem loader 的 AND 数代理：对不同 gauge 下的 angle_words 跑 plan()，比较 paired products。

代理指标：`plan()['transformed_paired_products']`（= Σ over 输出基向量 (rank+1)//2）
      和 `untransformed_paired_products`。
这只是编译器那套构造的 AND 数；maoxin 的构造不同，但如果 gauge 能显著降低代理，值得跟进。
"""
import sys
import numpy as np

C = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov10c/sources/dfthcsos_8p5558_complete_with_compiler/dfthcsos_verified_8p555840/compiler'
sys.path.insert(0, C)
import rank_parity as RP

z = np.load('/Users/yurentao/Documents/分析/kaggle/QC/submissions/v29/dfthcsos/submission.npz',
            allow_pickle=True)
W = z['angle_words']
tree = z['tree_edges']
BROT = 8
LOWBITS = 2

print(f'angle_words {W.shape}  tree_edges {tree.shape}')

# delta 的形状：编译器期望 (count, J)，count = 地址数（1220），J = 每个 loader 的边数 × brot？
# 从 main() 的用法推断：batch_size 边 → J = 5*(brot-1)? 先试 batch=5
def proxy(words, label):
    for batch in (5,):
        J = batch * (BROT - 1)
        d = words[:, :J].astype(np.int64)
        try:
            ac, terms, rep = RP.plan(d, BROT, LOWBITS)
            print(f'  {label:<28} batch={batch} H={rep["H"]} L={rep["L"]} O={rep["O"]}  '
                  f'untransformed={rep["untransformed_paired_products"]}  '
                  f'transformed={rep["transformed_paired_products"]}')
            return rep["transformed_paired_products"]
        except Exception as e:
            print(f'  {label:<28} batch={batch} 失败: {str(e)[:80]}')
            return None

base = proxy(W, '原始 words')
if base is None:
    sys.exit(1)

# gauge 变体：每条边整体异或常数 / 取反 / 与 0xFF 异或
variants = {
    '全部取反 (255-w)': 255 - W,
    '异或 0x80': W ^ 0x80,
    '每条边异或 1': W ^ 1,
}
for name, wv in variants.items():
    r = proxy(wv.astype(np.int64), name)
    if r:
        print(f'      ⇒ vs 原始 {(r/base-1)*100:+.1f}%')
