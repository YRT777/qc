"""用 macOS 的 kickmix 替代 Linux .so，跑 mrmeows 的 rebuild_family。

目的：拿到「可重建的 chem 家族」，作为 C2（λ 均匀化）的起点。
"""
import sys, os
from pathlib import Path

ROOT = Path('/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/nov5/mrmeows_open/sources/dfthcsos_8p5558_complete_with_compiler/dfthcsos_verified_8p555840')
KICK_MAC = '/Users/yurentao/Documents/分析/kaggle/QC/data/raw/public_parts/mrmeows_circuits/sources/invsqrt_19p945_front38_source/invsqrt_verified_10412405_front38/source/baseline/official/kickmix'

# 先放我们的 kickmix（macOS 可导入），再放 compiler
sys.path.insert(0, KICK_MAC)
sys.path.insert(0, str(ROOT / 'compiler'))
sys.path.insert(0, str(ROOT / 'runtime'))

import kickmix as km
print('kickmix 来自:', km.__file__)

try:
    from certificate_rebuild import rebuild_family
    print('✓ certificate_rebuild 导入成功')
except Exception as e:
    print('✗ 导入失败:', type(e).__name__, str(e)[:300])
    raise SystemExit(1)

out = Path('/Users/yurentao/Documents/分析/kaggle/QC/experiments/chem_c2/rebuild_mac')
if out.exists():
    import shutil
    shutil.rmtree(out)
try:
    comp = rebuild_family(ROOT, out, native_shots=1)
    print('✓ rebuild 成功')
    d = out / 'dfthcsos'
    print('  产物:', sorted(x.name for x in d.iterdir())[:5], '...', len(list(d.iterdir())), '个文件')
except Exception as e:
    print('✗ rebuild 失败:', type(e).__name__)
    print(str(e)[:600])
