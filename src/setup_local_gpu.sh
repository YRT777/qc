#!/usr/bin/env bash
# 本机 M1 GPU 跑 DF-THC-SOS 训练的环境搭建
#
# 背景（2026-10-29 实测）：
#   - Apple 官方 jax-metal（0.1.1，2025 停维护）缺 eigh 算子，训练直接崩，不要用
#   - 必须用 jax-graft（XLA:GPU 路线，平台名 mtl），eigh 走 Accelerate LAPACK，带梯度
#   - jax-graft 要求 Python >=3.12 + jax >=0.10
#     而 miniforge 是 Python 3.10，pip 只显示 jax 最高 0.6.2（被版本过滤）
#     ⇒ 必须用 WorkBuddy 自带的 Python 3.13.12
#
# 实测性能：200 epoch 32.4 秒（Kaggle CPU 4 核要 140 秒，4.3 倍加速）
#          5 万 epoch 预计 2.25 小时；内存峰值 1.10 GB / 8 GB
#
# 用法：
#   bash src/setup_local_gpu.sh install     # 首次安装（约 630 MB）
#   bash src/setup_local_gpu.sh check       # 自检（不跑训练）
#   bash src/setup_local_gpu.sh probe       # 200 epoch 测速（约 35 秒）
#   bash src/setup_local_gpu.sh train 8 100 40 50000   # 完整训练 R B C epochs

set -euo pipefail

QC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
P313="$HOME/.workbuddy/binaries/python/versions/3.13.12/bin"
T="$QC/.jaxgraft"
KIT="$QC/data/raw/starter_kit/starter_kit"

die() { echo "[ERROR] $*" >&2; exit 1; }

[ -x "$P313/python3" ] || die "找不到 Python 3.13：$P313/python3"
[ -d "$KIT" ]          || die "找不到 starter kit：$KIT（先 kaggle datasets download sohier/verifiable-circuit-compilation-starter-kit）"

case "${1:-}" in

install)
    echo "==> 安装到 $T"
    mkdir -p "$T"
    "$P313/pip" install --target "$T" --upgrade jax jaxlib jax-graft
    "$P313/pip" install --target "$T" --upgrade optax chex absl-py
    echo "==> 完成"
    "$0" check
    ;;

check)
    PYTHONPATH="$T:$KIT" "$P313/python3" -u - <<'PY'
import jax, jax.numpy as jnp, numpy as np
print('jax     :', jax.__version__)
print('backend :', jax.default_backend())
print('devices :', jax.devices())
# eigh 是整件事的关键，必须验证前向 + 梯度
A = jnp.eye(8, dtype=jnp.float32) + 0.1
w = jnp.linalg.eigvalsh(A)
g = jax.grad(lambda x: jnp.sum(jnp.linalg.eigvalsh(x)))(A)
print('eigvalsh:', np.asarray(w).round(3), ' OK')
print('grad    : shape', np.asarray(g).shape, ' OK')
from starter.task1_factorization.train_df_thc_qaggle import train_system
print('train_system 导入 OK')
PY
    ;;

probe)
    echo "==> 200 epoch 测速（(20,100,40)，约 35 秒）"
    PYTHONPATH="$T:$KIT" "$P313/python3" -u - <<'PY'
import jax, time
print('backend:', jax.default_backend())
from starter.task1_factorization.train_df_thc_qaggle import train_system
t0 = time.time()
train_system('FeMoCo76o113e', epochs=200, lr=0.001, print_interval=50,
             rank=20, bases=100, copies=40, seed=0, rho=0.0001, epsilon_dfthc=0.01,
             use_best_solution=False, save=False, output_file='/tmp/graft_probe.npz')
dt = time.time() - t0
print(f'>>> 200 epoch {dt:.1f}s = {200/dt:.2f} ep/s ; 5万 epoch 约 {50000/(200/dt)/3600:.2f} 小时')
PY
    ;;

train)
    R="${2:?用法: train <R> <B> <C> <epochs>}"
    B="${3:?}"; C="${4:?}"; EP="${5:?}"
    OUT="$QC/data/processed/factorization_${R}_${B}_${C}_ep${EP}.npz"
    mkdir -p "$(dirname "$OUT")"
    echo "==> 训练 (R=$R, B=$B, C=$C) $EP epoch → $OUT"
    echo "    后台跑：nohup bash $0 train $R $B $C $EP > $QC/logs/train_${R}_${B}_${C}.log 2>&1 &"
    PYTHONPATH="$T:$KIT" "$P313/python3" -u - <<PY
import jax, time
from starter.task1_factorization.train_df_thc_qaggle import train_system
t0 = time.time()
train_system('FeMoCo76o113e', epochs=$EP, lr=0.001, print_interval=500,
             rank=$R, bases=$B, copies=$C, seed=0, rho=0.0001, epsilon_dfthc=0.01,
             use_best_solution=False, save=False, output_file='$OUT')
print(f'>>> 耗时 {(time.time()-t0)/3600:.2f} 小时')
PY
    ;;

*)
    sed -n '2,20p' "$0"
    exit 1
    ;;
esac
