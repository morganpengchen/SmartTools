# coding=utf-8
"""
SmartAPICollector 独立入口
直接运行，不依赖掘金策略 algo/init 框架
token 从 config.json 读取，随时可执行

用法：
    python main.py
"""
from __future__ import print_function, absolute_import
import sys
import traceback
from datetime import datetime
from gm.api import set_token
from utils.path_helper import load_config
from api_collector import collect_all


def main():
    start_time = datetime.now()
    print(f'\n{"="*80}')
    print(f'[SmartAPICollector] 启动时间: {start_time.strftime("%Y-%m-%d %H:%M:%S")}')
    print(f'{"="*80}')

    # 从 config.json 读取 token 并初始化掘金API
    cfg = load_config()
    token = cfg.get('token', '')
    if not token:
        print('[ERROR] config.json 中 token 为空，请设置后重试')
        sys.exit(1)

    try:
        set_token(token)
        print('[OK] 掘金API token 初始化成功')
    except Exception as e:
        print(f'[ERROR] token 初始化失败: {e}')
        traceback.print_exc()
        sys.exit(1)

    # 执行采集
    try:
        errors = collect_all()
    except Exception as e:
        print(f'\n[ERROR] 采集过程发生未预期错误: {e}')
        traceback.print_exc()
        errors = [str(e)]

    # 汇总结果
    end_time = datetime.now()
    elapsed = (end_time - start_time).total_seconds()
    print(f'\n{"="*80}')
    print(f'[SmartAPICollector] 完成时间: {end_time.strftime("%Y-%m-%d %H:%M:%S")}')
    print(f'[SmartAPICollector] 耗时: {elapsed:.1f}s')

    if errors:
        print(f'\n[WARN] 以下模块出现错误（共 {len(errors)} 个）：')
        for i, err in enumerate(errors, 1):
            print(f'  {i}. {err}')
        sys.exit(1)
    else:
        print('[SmartAPICollector] 全部模块采集成功')
        sys.exit(0)


if __name__ == '__main__':
    main()
