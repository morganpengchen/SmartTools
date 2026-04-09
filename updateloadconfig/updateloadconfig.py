# -*- coding: utf-8 -*-
"""
配置同步 + 日志清理 + 执行目录清理工具

功能（通过 JSON 配置的 enable_* 开关控制）:
  1. sync        - 从 source 最新日期目录复制 context_setting.json 到 N/R 目标目录
  2. clean-logs  - 清理 target* 下一层 Log 目录的 .txt 文件 + *holding 下 api_call*.json 文件
  3. clean-exec  - 清理 execution_folder 下除 target* 和 *holding* 外的其他文件/目录

使用方式:
  python updateloadconfig.py              # 按 enable_* 开关执行已启用的功能
  python updateloadconfig.py sync         # 强制只执行同步
  python updateloadconfig.py clean-logs   # 强制只执行清理日志
  python updateloadconfig.py clean-exec   # 强制只执行清理执行目录
  python updateloadconfig.py all          # 强制执行全部（忽略开关）
"""
import os
import re
import json
import shutil
import argparse
import fnmatch
from pathlib import Path
from typing import Optional

CONFIG_FILE = Path(__file__).parent / "updateloadconfig.json"
CONFIG_FILENAME = "context_setting.json"


def load_config() -> dict:
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    return {}


# ══════════════════════════════════════════════════════════════
# 功能1: 同步配置
# ══════════════════════════════════════════════════════════════

def find_latest_date_folder(source: str) -> Optional[str]:
    source_path = Path(source)
    if not source_path.exists():
        print(f"  [错误] source 目录不存在: {source}")
        return None

    date_pattern = re.compile(r"^\d{8}$")
    all_dates = []
    for month_dir in sorted(source_path.iterdir()):
        if not month_dir.is_dir():
            continue
        for day_dir in month_dir.iterdir():
            if day_dir.is_dir() and date_pattern.match(day_dir.name):
                all_dates.append(day_dir)

    if not all_dates:
        print(f"  [错误] 未找到任何日期目录 (YYYYMMDD): {source}")
        return None

    return str(sorted(all_dates, key=lambda d: d.name, reverse=True)[0])


def cmd_sync(cfg: dict):
    print("━━ 1. 同步配置 ━━")
    source = cfg.get("source", "")
    target_n = cfg.get("target_n", "")
    target_r = cfg.get("target_r", "")

    if not source:
        print("  [错误] 未配置 source")
        return

    latest = find_latest_date_folder(source)
    if not latest:
        return

    print(f"  最新日期: {Path(latest).name}")
    latest_path = Path(latest)
    copied = 0

    for mode, target in [("N", target_n), ("R", target_r)]:
        if not target:
            continue
        src_file = latest_path / mode / CONFIG_FILENAME
        if not src_file.exists():
            print(f"  [跳过] {mode} 配置不存在: {src_file}")
            continue
        target_path = Path(target)
        target_path.mkdir(parents=True, exist_ok=True)
        dst_file = target_path / CONFIG_FILENAME
        shutil.copy2(str(src_file), str(dst_file))
        copied += 1
        print(f"  [OK] {mode}: {src_file.name} → {dst_file}")

    print(f"  完成: 复制 {copied} 个文件\n")


# ══════════════════════════════════════════════════════════════
# 功能2: 清理日志
#   - execution_folder 下 target* 子目录内一层 Log/ 目录的 *.txt 文件
#   - execution_folder 下 *holding* 子目录内的 api_call*.json 文件
# ══════════════════════════════════════════════════════════════

def cmd_clean_logs(cfg: dict):
    print("━━ 2. 清理日志 ━━")
    exec_folder = cfg.get("execution_folder", "")
    if not exec_folder:
        print("  [跳过] execution_folder 未配置\n")
        return

    exec_path = Path(exec_folder)
    if not exec_path.exists():
        print(f"  [错误] execution_folder 不存在: {exec_folder}\n")
        return

    deleted = 0

    # (A) target* 下一层 Log/ 目录的 *.txt 文件
    for item in exec_path.iterdir():
        if item.is_dir() and fnmatch.fnmatch(item.name.lower(), "target*"):
            log_dir = item / "Log"
            if not log_dir.exists():
                log_dir = item / "log"  # 大小写兼容
            if not log_dir.exists() or not log_dir.is_dir():
                continue
            for txt_file in log_dir.glob("*.txt"):
                if txt_file.is_file():
                    txt_file.unlink()
                    deleted += 1
                    print(f"  [删除] {txt_file}")

    # (B) *holding* 下 api_call*.json 文件
    for item in exec_path.iterdir():
        if item.is_dir() and fnmatch.fnmatch(item.name.lower(), "*holding*"):
            for json_file in item.glob("api_call*.json"):
                if json_file.is_file():
                    json_file.unlink()
                    deleted += 1
                    print(f"  [删除] {json_file}")

    if deleted == 0:
        print("  无日志需要清理")
    else:
        print(f"  完成: 删除 {deleted} 个文件")
    print()


# ══════════════════════════════════════════════════════════════
# 功能3: 清理执行目录
#   - 删除 execution_folder 下除 target* 和 *holding* 外的其他文件/目录
# ══════════════════════════════════════════════════════════════

def _is_protected(name: str) -> bool:
    name_lower = name.lower()
    return fnmatch.fnmatch(name_lower, "target*") or fnmatch.fnmatch(name_lower, "*holding*")


def cmd_clean_exec(cfg: dict):
    print("━━ 3. 清理执行目录 ━━")
    exec_folder = cfg.get("execution_folder", "")
    if not exec_folder:
        print("  [跳过] execution_folder 未配置\n")
        return

    exec_path = Path(exec_folder)
    if not exec_path.exists():
        print(f"  [错误] execution_folder 不存在: {exec_folder}\n")
        return

    print(f"  目录: {exec_folder}")
    print(f"  保留: target* 和 *holding*")

    deleted_files = 0
    deleted_dirs = 0
    skipped = 0

    for item in sorted(exec_path.iterdir()):
        if _is_protected(item.name):
            skipped += 1
            print(f"  [保留] {item.name}")
            continue

        if item.is_file():
            item.unlink()
            deleted_files += 1
            print(f"  [删除] 文件: {item.name}")
        elif item.is_dir():
            shutil.rmtree(str(item))
            deleted_dirs += 1
            print(f"  [删除] 目录: {item.name}/")

    print(f"  完成: 删除 {deleted_files} 文件 + {deleted_dirs} 目录, 保留 {skipped} 项\n")


# ══════════════════════════════════════════════════════════════
# 主入口
# ══════════════════════════════════════════════════════════════

def main():
    cfg = load_config()

    parser = argparse.ArgumentParser(
        description="配置同步 + 日志清理 + 执行目录清理",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "command", nargs="?", default="auto",
        choices=["auto", "sync", "clean-logs", "clean-exec", "all"],
        help=(
            "auto        按 enable_* 开关执行（默认）\n"
            "sync        强制同步配置\n"
            "clean-logs  强制清理日志\n"
            "clean-exec  强制清理执行目录\n"
            "all         强制执行全部"
        ),
    )
    args = parser.parse_args()

    print(f"配置文件: {CONFIG_FILE}\n")

    if args.command == "auto":
        # 按开关执行
        if cfg.get("enable_sync", False):
            cmd_sync(cfg)
        else:
            print("━━ 1. 同步配置 [关闭] ━━\n")

        if cfg.get("enable_clean_logs", False):
            cmd_clean_logs(cfg)
        else:
            print("━━ 2. 清理日志 [关闭] ━━\n")

        if cfg.get("enable_clean_exec", False):
            cmd_clean_exec(cfg)
        else:
            print("━━ 3. 清理执行目录 [关闭] ━━\n")

    elif args.command == "sync":
        cmd_sync(cfg)
    elif args.command == "clean-logs":
        cmd_clean_logs(cfg)
    elif args.command == "clean-exec":
        cmd_clean_exec(cfg)
    elif args.command == "all":
        cmd_sync(cfg)
        cmd_clean_logs(cfg)
        cmd_clean_exec(cfg)


if __name__ == "__main__":
    main()
