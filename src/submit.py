#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QC 赛提交器 —— 绕过 kaggle CLI 的错误吞噬，直接调 API 并打印真实原因。

为什么不用 `kaggle competitions submit`：
    1. 本赛要求文件名**必须恰好是** `submission.zip`，否则服务端返回 400
       `Submission not allowed: Submission files must be named "submission.zip" for this Competition.`
       而 CLI 把这行吞掉，只显示 `400 Client Error: Bad Request`（踩坑 P16）。
    2. 任何 4xx 的 response body 都看不到（踩坑 P17）。

本脚本做的事：
    1. 先跑结构校验（可跳过）
    2. 把包复制/改名为 submission.zip 到临时 staging 目录
    3. StartSubmissionUpload → 上传到 GCS → CreateSubmission
    4. 任何失败都打印服务端原始 JSON

用法：
    python3 submit.py <包.zip>                       # 提交
    python3 submit.py <包.zip> --dry-run             # 只校验与改名，不上传
    python3 submit.py <包.zip> -m "说明"              # 带说明
    python3 submit.py <包.zip> --skip-validate        # 跳过结构校验（不推荐）

退出码：0 成功 / 1 失败
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

COMPETITION = 'google-verifiable-quantum-circuit-compilation'
API = 'https://api.kaggle.com/v1/competitions.CompetitionApiService'
REQUIRED_NAME = 'submission.zip'   # 本赛强制
TOKEN_PATH = Path.home() / '.kaggle' / 'access_token'
VALIDATOR = Path(__file__).with_name('validate_submission.py')


def read_token() -> str:
    if not TOKEN_PATH.exists():
        sys.exit(f'[ERROR] 找不到 {TOKEN_PATH}（需要 kaggle access_token 做 Bearer 认证）')
    tok = TOKEN_PATH.read_text().strip()
    if not tok:
        sys.exit(f'[ERROR] {TOKEN_PATH} 是空的')
    return tok


def validate(zip_path: Path) -> bool:
    """跑结构校验器；返回是否可继续。"""
    if not VALIDATOR.exists():
        print(f'[WARN ] 找不到校验器 {VALIDATOR}，跳过结构校验')
        return True
    r = subprocess.run([sys.executable, str(VALIDATOR), str(zip_path)],
                       capture_output=True, text=True)
    print(r.stdout.rstrip())
    if r.returncode == 1:
        print('\n[ABORT] 结构校验有 ERROR，拒绝提交。')
        return False
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description='QC 赛提交器（绕过 CLI 错误吞噬）')
    ap.add_argument('archive', help='要提交的 .zip 包')
    ap.add_argument('-m', '--message', default='', help='提交说明（英文更稳）')
    ap.add_argument('--dry-run', action='store_true', help='只校验 + 改名，不上传')
    ap.add_argument('--skip-validate', action='store_true', help='跳过结构校验')
    args = ap.parse_args()

    src = Path(args.archive).expanduser().resolve()
    if not src.exists():
        sys.exit(f'[ERROR] 文件不存在：{src}')
    size = src.stat().st_size
    print(f'包：{src}')
    print(f'大小：{size / 1e6:.2f} MB')
    print('=' * 66)

    if not args.skip_validate and not validate(src):
        return 1

    # 强制改名为 submission.zip（本赛要求）
    if src.name != REQUIRED_NAME:
        print(f'\n[INFO ] 文件名不是 {REQUIRED_NAME}，将复制并改名（本赛强制要求）')
    staging = Path(tempfile.mkdtemp(prefix='qc_submit_'))
    dst = staging / REQUIRED_NAME
    shutil.copy2(src, dst)
    print(f'[INFO ] 提交用文件：{dst}')

    if args.dry_run:
        print(f'\n[DRY-RUN] 校验与改名完成，未上传。文件留在 {staging}')
        return 0

    try:
        import requests
    except ImportError:
        sys.exit('[ERROR] 需要 requests：pip install requests')

    token = read_token()
    H = {'Authorization': f'Bearer {token}'}

    # ---- 1. 申请上传槽
    print('\n[1/3] StartSubmissionUpload ...')
    r = requests.post(f'{API}/StartSubmissionUpload', headers=H, timeout=120, json={
        'competitionName': COMPETITION,
        'fileName': REQUIRED_NAME,
        'contentLength': size,
        'lastModifiedEpochSeconds': int(src.stat().st_mtime),
    })
    print(f'      HTTP {r.status_code}')
    if r.status_code != 200:
        print('      服务端原文：', r.text[:800])
        return 1
    info = r.json()
    upload_url, blob_token = info.get('createUrl'), info.get('token')
    if not upload_url or not blob_token:
        print('      返回缺字段：', json.dumps(info)[:600])
        return 1

    # ---- 2. 上传（流式，避免大文件吃内存）
    print('[2/3] 上传文件 ...')
    t0 = time.time()
    with open(dst, 'rb') as fh:
        up = requests.put(upload_url, data=fh,
                          headers={'Content-Type': 'application/octet-stream'},
                          timeout=1800)
    print(f'      HTTP {up.status_code}   用时 {time.time() - t0:.1f}s')
    if up.status_code >= 300:
        print('      服务端原文：', up.text[:800])
        return 1

    # ---- 3. 创建提交
    print('[3/3] CreateSubmission ...')
    body = {'competitionName': COMPETITION, 'blobFileTokens': blob_token}
    if args.message:
        body['submissionDescription'] = args.message
    cr = requests.post(f'{API}/CreateSubmission', headers=H, timeout=300, json=body)
    print(f'      HTTP {cr.status_code}')
    if cr.status_code != 200:
        print('      服务端原文：', cr.text[:1200])
        hint = cr.text
        if 'must be named' in hint:
            print('      ↳ 提示：文件名必须是 submission.zip（本脚本应已处理，检查是否被覆盖）')
        elif 'quota' in hint.lower() or 'limit' in hint.lower():
            print('      ↳ 提示：可能是每日提交位用完（每天 5 次，UTC 00:00 重置 = 北京 08:00）')
        elif 'not found' in hint.lower():
            print('      ↳ 提示：竞赛名写错或已结束')
        return 1

    print('\n✅ 提交成功')
    print(json.dumps(cr.json(), ensure_ascii=False, indent=2)[:800])
    print(f'\n查看状态：kaggle competitions submissions -c {COMPETITION}')
    print('打分约需 45 分钟。出分后立刻回填 00_思路档案/08_索引_提交与分数.md')
    return 0


if __name__ == '__main__':
    sys.exit(main())
