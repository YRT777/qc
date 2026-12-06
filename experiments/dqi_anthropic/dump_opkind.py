"""打印 OpKind 的全部成员 + 名字，用于构造 kind -> kmx 助记符的映射。"""
import sys
R = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/anthropic_repo'
sys.path.insert(0, R)

from uncompute.ops import OpKind
print('OpKind 成员数:', len(OpKind.__members__))
for name, val in OpKind.__members__.items():
    print(f'  {name:24s} = {val.value if hasattr(val,"value") else val}')
