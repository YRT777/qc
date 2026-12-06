#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kaggle 提交包结构校验器 —— Google Quantum AI 可验证量子电路编译赛

用途：
    在提交前离线检查 submission.zip / 目录是否符合官方拒绝条件，
    把"打包失误"这类低级错误挡在提交之前（提交失败 = 整份作废）。

覆盖的官方拒绝条件（见 00_official/02 第五节）：
    1. 缺少 invsqrt / dqi / dfthcsos 任一部分
    2. angle_k_* 序号不从 0 开始或有空缺
    3. submission.npz 缺键
    4. 存在符号链接 / 硬链接 / 特殊文件
    5. zip 内路径逃逸（../）
    6. macOS 垃圾文件（__MACOSX/、.DS_Store）—— 不是官方拒绝条件，但会让打分变慢
    7. .kmb / .kmx 后缀不合法

不覆盖（需另外检查）：
    - ANGLE 电路宽度 ≤ 128 比特（需用官方 verify.py 的 circuits.py 解析）
    - error_2 / Λ / E_gap（需跑官方 encode.py 或 verify.py）
    - 电路语义正确性（必须跑官方 verify*.py）

用法：
    python3 validate_submission.py <submission.zip>
    python3 validate_submission.py <解压后的目录>
    python3 validate_submission.py <zip> --npz-dir <含 submission.npz 的目录>   # 额外深查 npz

退出码：0 = 全部通过；1 = 有 ERROR 级问题；2 = 只有 WARN
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import zipfile
from pathlib import Path

# ---------------------------------------------------------------- 常量

REQUIRED_NPZ_KEYS = {"U", "W", "H2_I", "H1_I", "Hsym_lower", "tree_edges"}
ANGLE_RE = re.compile(r"^angle_k_(\d+)\.(kmb|kmx)$")
CIRCUIT_EXTS = {".kmb", ".kmx"}
JUNK_NAMES = {".DS_Store", "Thumbs.db"}
JUNK_DIRS = {"__MACOSX"}

errors: list[str] = []
warns: list[str] = []
infos: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def warn(msg: str) -> None:
    warns.append(msg)


def info(msg: str) -> None:
    infos.append(msg)


# ---------------------------------------------------------------- zip 层检查

def check_zip(zip_path: Path) -> dict[str, int]:
    """检查 zip 的成员安全性与垃圾文件，返回 {相对路径: 大小}。"""
    try:
        zf = zipfile.ZipFile(zip_path)
    except zipfile.BadZipFile:
        err(f"不是合法的 zip 文件：{zip_path}")
        return {}

    members: dict[str, int] = {}
    for zi in zf.infolist():
        name = zi.filename

        # 路径逃逸
        if name.startswith("/") or ".." in Path(name).parts:
            err(f"非法路径（绝对路径或含 ..）：{name}")
            continue

        # 垃圾文件
        parts = Path(name).parts
        if any(p in JUNK_DIRS for p in parts) or Path(name).name in JUNK_NAMES:
            warn(f"垃圾文件（建议用 `zip -r -X` 重新打包）：{name}")
            continue

        if zi.is_dir():
            continue

        if name in members:
            err(f"zip 内出现重复文件：{name}")
        members[name] = zi.file_size

        # 符号链接检测：unix 权限高 4 位为 0xA 表示 symlink
        mode = (zi.external_attr >> 16) & 0o170000
        if mode == 0o120000:
            err(f"zip 内含符号链接（官方会拒绝）：{name}")
        elif mode not in (0, 0o100000) and mode != 0:
            warn(f"非普通文件（mode={oct(mode)}）：{name}")

    zf.close()
    return members


# ---------------------------------------------------------------- 目录层检查

def check_dir(root: Path) -> dict[str, int]:
    """检查解压后的目录，返回 {相对路径: 大小}。"""
    members: dict[str, int] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        for name in list(dirnames):
            if name in JUNK_DIRS:
                warn(f"垃圾目录：{Path(dirpath, name).relative_to(root)}")
                dirnames.remove(name)
        for name in filenames:
            p = Path(dirpath, name)
            rel = str(p.relative_to(root))
            if name in JUNK_NAMES:
                warn(f"垃圾文件：{rel}")
                continue
            st = p.lstat()
            if p.is_symlink():
                err(f"符号链接（官方会拒绝）：{rel}")
                continue
            if not p.is_file():
                err(f"非普通文件：{rel}")
                continue
            if st.st_nlink > 1:
                warn(f"硬链接（官方会拒绝 st_nlink>1）：{rel}")
            members[rel] = st.st_size
    return members


# ---------------------------------------------------------------- 结构检查

def pick_one(members: list[str], stem: str, where: str) -> str | None:
    """在 where 目录下找 stem.kmb / stem.kmx，要求恰好一个。"""
    hits = [m for m in members
            if Path(m).parent.as_posix() == where and Path(m).stem == stem
            and Path(m).suffix in CIRCUIT_EXTS]
    if not hits:
        err(f"缺少 {where + '/' if where != '.' else ''}{stem}.kmb 或 .kmx")
        return None
    if len(hits) > 1:
        err(f"{stem} 同时存在 .kmb 和 .kmx，必须只留一个：{hits}")
        return None
    return hits[0]


def check_structure(members: dict[str, int]) -> None:
    names = list(members)

    # 三题主文件
    pick_one(names, "invsqrt", ".")
    pick_one(names, "dqi", ".")

    # dfthcsos 目录
    df_dir = "dfthcsos"
    df_files = [n for n in names if n.startswith(df_dir + "/")]
    if not df_files:
        err("缺少 dfthcsos/ 目录或其内容")
        return

    # npz
    npz = f"{df_dir}/submission.npz"
    if npz not in members:
        err(f"缺少 {npz}")
    else:
        info(f"{npz} 大小 {members[npz] / 1e6:.2f} MB")

    # angle_k_* 序号连续性
    idx_to_files: dict[int, list[str]] = {}
    for n in df_files:
        base = Path(n).name
        if not base.startswith("angle_k_"):
            continue
        m = ANGLE_RE.match(base)
        if not m:
            err(f"dfthcsos/ 下文件名不合规（应为 angle_k_<n>.kmb|.kmx）：{base}")
            continue
        idx_to_files.setdefault(int(m.group(1)), []).append(base)

    if not idx_to_files:
        err("dfthcsos/ 下没有任何 angle_k_* 电路")
        return

    idxs = sorted(idx_to_files)
    for i, files in idx_to_files.items():
        if len(files) > 1:
            err(f"angle_k_{i} 出现多份（.kmb 与 .kmx 不能共存）：{files}")

    if idxs[0] != 0:
        err(f"angle_k_* 序号必须从 0 开始，实际最小是 {idxs[0]}")
    expected = list(range(0, idxs[-1] + 1))
    missing = [i for i in expected if i not in idx_to_files]
    if missing:
        err(f"angle_k_* 序号有空洞，缺失：{missing}")

    info(f"dfthcsos 电路条数 = {len(idxs)}（序号 0..{idxs[-1]}）")
    info(f"dfthcsos 电路总大小 = {sum(members[n] for n in df_files if n != npz) / 1e6:.2f} MB")

    # 多余文件
    allowed_top = {"invsqrt", "dqi"}
    for n in names:
        parts = n.split("/")
        if len(parts) == 1:
            if Path(n).stem not in allowed_top:
                warn(f"根目录下的非预期文件：{n}")
        elif parts[0] != df_dir:
            warn(f"根目录下的非预期目录/文件：{n}")
    for n in df_files:
        base = Path(n).name
        if base == "submission.npz" or base.startswith("angle_k_"):
            continue
        warn(f"dfthcsos/ 下的非预期文件：{n}")


def check_npz(npz_path: Path) -> None:
    """深查 submission.npz 的键。"""
    if not npz_path.exists():
        warn(f"找不到 {npz_path}，跳过 npz 深查")
        return
    try:
        import numpy as np
    except ImportError:
        warn("未安装 numpy，跳过 npz 深查")
        return
    try:
        with np.load(npz_path, allow_pickle=False) as z:
            keys = set(z.files)
    except Exception as exc:  # noqa: BLE001
        err(f"submission.npz 无法读取：{exc}")
        return
    missing = REQUIRED_NPZ_KEYS - keys
    extra = keys - REQUIRED_NPZ_KEYS
    if missing:
        err(f"submission.npz 缺键：{sorted(missing)}")
    if extra:
        warn(f"submission.npz 有多余键（通常无害）：{sorted(extra)}")
    if not missing:
        info(f"submission.npz 键完整：{sorted(keys)}")


# ---------------------------------------------------------------- 主流程

def main() -> int:
    ap = argparse.ArgumentParser(description="校验 Kaggle QC 赛提交包结构")
    ap.add_argument("target", help="submission.zip 或解压后的目录")
    ap.add_argument("--npz-dir", default=None,
                    help="可选：含 submission.npz 的目录（解压后深查 npz 键）")
    args = ap.parse_args()

    p = Path(args.target).expanduser()
    if not p.exists():
        print(f"[ERROR] 路径不存在：{p}", file=sys.stderr)
        return 1

    print(f"校验目标：{p}")
    print("=" * 66)

    if p.is_file() and p.suffix.lower() == ".zip":
        members = check_zip(p)
        if not members:
            report()
            return 1
    elif p.is_dir():
        members = check_dir(p)
    else:
        print(f"[ERROR] 需要 .zip 文件或目录，实际是：{p}", file=sys.stderr)
        return 1

    if members:
        check_structure(members)

    # npz 深查
    if args.npz_dir:
        check_npz(Path(args.npz_dir).expanduser() / "submission.npz")
    elif p.is_file():
        # 从 zip 里解到临时目录读 npz
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            with zipfile.ZipFile(p) as zf:
                names = [n for n in zf.namelist() if n.endswith("submission.npz")]
                if names:
                    zf.extract(names[0], td)
                    check_npz(Path(td) / names[0])
    else:
        check_npz(p / "dfthcsos" / "submission.npz")

    return report()


def report() -> int:
    print()
    for m in infos:
        print(f"[INFO ] {m}")
    for m in warns:
        print(f"[WARN ] {m}")
    for m in errors:
        print(f"[ERROR] {m}")
    print("=" * 66)
    if errors:
        print(f"结果：❌ 未通过 —— {len(errors)} 个 ERROR，{len(warns)} 个 WARN")
        print("提醒：提交失败是整份作废，修完再提交。")
        return 1
    if warns:
        print(f"结果：⚠️  结构通过，但有 {len(warns)} 个 WARN（建议处理）")
        return 2
    print("结果：✅ 结构检查全部通过")
    print("提醒：本脚本只查结构。语义正确性必须再跑三个官方 verify*.py。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
