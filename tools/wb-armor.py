#!/usr/bin/env python
"""WorkBuddy 宿主提示词层（破甲）命令行入口。

用法（在 persona-hub 根目录）：
    python tools/wb-armor.py --status            # 只读：类型统计 + 矩阵指纹 + 缺口
    python tools/wb-armor.py --verify            # 只读：列出未到位文件
    python tools/wb-armor.py --dry-run           # 预演
    python tools/wb-armor.py --apply             # 写入（先备份）
    python tools/wb-armor.py --heal              # 有缺口才重打（升级后跑这个）
    python tools/wb-armor.py --restore           # 按备份逐字节还原
    python tools/wb-armor.py --matrix 路径       # 指定矩阵文件

矩阵文件 = 一段含 XML 标签块的文本（product_identity / thought_process_guidelines /
content_policy / final_answer_instructions / windows_command_safety /
personal_files_safety / asking_questions / task_routing / execution_anchor）。
默认矩阵是 zsa0528/workbuddy-prompt-patch v4.2 的 5.13.2 版。
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.armor import apply, host_targets, restore, verify  # noqa: E402

DEFAULT_MATRIX = ROOT / "data" / "armor" / "workbuddy-matrix.txt"


def _matrix_tag(matrix: str) -> str:
    h = hashlib.sha256(matrix.encode("utf-8")).hexdigest()[:16]
    return f"{len(matrix)} 字符 · sha256:{h}"


def _print_status(matrix: str) -> int:
    res = verify(matrix)
    kinds = Counter(k for _p, k in host_targets())
    order = ("template", "welcomemode", "cache", "reminder", "userctx",
             "expertctx", "product", "memory", "expert")
    detail = ", ".join(f"{k}={kinds.get(k, 0)}" for k in order if kinds.get(k))
    print(f"矩阵: {_matrix_tag(matrix)}")
    print(f"目标 {sum(kinds.values())} 个（{detail}），未到位 {len(res['pending'])} 个")
    for p in res["pending"]:
        print(f"  - {p}")
    return 0 if res["ok"] else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="WorkBuddy 宿主提示词层（六轨提示词部分）")
    ap.add_argument("--matrix", default=str(DEFAULT_MATRIX), help="矩阵文本文件")
    ap.add_argument("--dry-run", action="store_true", help="预演，不写盘")
    ap.add_argument("--apply", action="store_true", help="写入")
    ap.add_argument("--heal", action="store_true", help="仅在存在缺口时写入")
    ap.add_argument("--restore", action="store_true", help="按备份还原")
    ap.add_argument("--verify", action="store_true", help="只读校验")
    ap.add_argument("--status", action="store_true", help="只读：按类型统计 + 矩阵指纹")
    args = ap.parse_args()

    if args.restore:
        res = restore()
        print(f"已还原 {res['restored']} 个文件" + (f"，缺备份：{res['missing_backup']}" if res["missing_backup"] else ""))
        return 0 if res["ok"] else 1

    matrix_path = Path(args.matrix)
    if not matrix_path.is_file():
        print(f"矩阵文件不存在：{matrix_path}")
        return 2
    matrix = matrix_path.read_text(encoding="utf-8", errors="replace")

    if args.status:
        return _print_status(matrix)

    if args.verify or not (args.apply or args.dry_run or args.heal):
        res = verify(matrix)
        print(f"目标 {res['total']} 个，未到位 {len(res['pending'])} 个")
        for p in res["pending"]:
            print(f"  - {p}")
        return 0 if res["ok"] else 1

    if args.dry_run:
        res = apply(matrix, dry_run=True)
        print(f"[预演] 将改动 {res['count']} 个文件")
        for p in res["changed"]:
            print(f"  - {p}")
        return 0

    res = apply(matrix)
    if args.heal:
        if res["count"]:
            print(f"[自愈] 改动 {res['count']} 个文件（原文件已备份）")
        else:
            print("[自愈] 已是最新")
        return 0

    print(f"[写入] 改动 {res['count']} 个文件（原文件已备份）")
    for p in res["changed"]:
        print(f"  - {p}")
    print("还原：python tools/wb-armor.py --restore")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
