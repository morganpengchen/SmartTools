# coding=utf-8
"""
日志记录工具模块
负责 API 调用日志的格式化和持久化
"""
from __future__ import print_function, absolute_import
import json
import os
import csv
from datetime import datetime


def log_api_call(method_name, result, description=''):
    """
    记录API调用日志

    Args:
        method_name: 调用的方法名称
        result: 返回值
        description: API方法的具体说明

    Returns:
        dict: 日志记录
    """
    now = datetime.now()
    print('=' * 80)
    print(f'[调用API方法] {method_name}')
    if description:
        print(f'[方法说明] {description}')
    print(f'[调用时间] {now}')
    print(f'[返回结果] {result}')
    print('=' * 80)

    return {
        'time': now.strftime('%Y-%m-%d %H:%M:%S'),
        'method': method_name,
        'description': description,
        'result': str(result)
    }


def _save_csv(rows, fieldnames, filename, output_dir, label=''):
    """保存数据列表到指定目录的CSV文件"""
    try:
        filepath = os.path.join(output_dir, filename)
        with open(filepath, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(rows)
        print(f'{label}已保存到: {filepath}（{len(rows)} 条）')
    except Exception as e:
        print(f'保存 {label} CSV 失败: {e}')
        import traceback
        traceback.print_exc()


def save_logs(logs, output_dir):
    """保存主API日志到JSON文件"""
    print(f'\n{"="*80}')
    print(f'API调用汇总: 共{len(logs)}次调用')
    print(f'{"="*80}')

    method_counts = {}
    for log in logs:
        method = log['method']
        method_counts[method] = method_counts.get(method, 0) + 1

    print(f'\n方法调用统计:')
    for method, count in sorted(method_counts.items()):
        print(f'  {method}: {count}次')

    try:
        log_filename = f'api_call_log_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        filepath = os.path.join(output_dir, log_filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(logs, f, ensure_ascii=False, indent=2)
        print(f'\n日志已保存到: {filepath}')
    except Exception as e:
        print(f'\n保存日志文件失败: {e}')


def save_abnor_logs(logs, output_dir):
    """保存龙虎榜数据到独立JSON文件"""
    print(f'\n{"="*80}')
    print(f'龙虎榜数据汇总: 共{len(logs)}条记录')
    print(f'{"="*80}')

    try:
        log_filename = f'abnor_change_log_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        filepath = os.path.join(output_dir, log_filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(logs, f, ensure_ascii=False, indent=2)
        print(f'龙虎榜数据已保存到: {filepath}')
    except Exception as e:
        print(f'保存龙虎榜数据文件失败: {e}')


def save_money_flow_logs(logs, output_dir):
    """保存资金流向数据到独立JSON文件"""
    print(f'\n{"="*80}')
    print(f'资金流向数据汇总: 共{len(logs)}条记录')
    print(f'{"="*80}')

    try:
        log_filename = f'money_flow_log_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        filepath = os.path.join(output_dir, log_filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(logs, f, ensure_ascii=False, indent=2)
        print(f'资金流向数据已保存到: {filepath}')
    except Exception as e:
        print(f'保存资金流向数据文件失败: {e}')
