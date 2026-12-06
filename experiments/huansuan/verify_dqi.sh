#!/bin/bash
# 用法: bash experiments/huansuan/verify_dqi.sh <dqi.kmb>
set -e
K="$1"
QF=~/Documents/分析/kaggle/QC
cd "$QF/data/raw/verifiers"
echo "验证 $K"
timeout 1700 ~/.workbuddy/binaries/python/versions/3.13.12/bin/python3 -c "
import sys; sys.path.insert(0,'invsqrt')
" 2>/dev/null
timeout 1700 ~/miniforge3/bin/python dqi/verify_submission_dqi.py "$K" 2>&1 | grep -E '"(status|score|num_qubits|toffoli_count|lambda_eff)"'
