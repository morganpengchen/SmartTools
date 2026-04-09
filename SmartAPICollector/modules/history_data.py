# coding=utf-8
"""
历史行情数据模块
通过 history() API 获取指定标的、频率、时间范围的行情数据
输出 CSV 到程序目录

配置项（config.json）：
  "history": true,
  "history_symbols": ["SZSE.300395"],
  "history_frequencies": ["tick", "60s"],
  "history_start": "2026-03-25 09:00:00",
  "history_end": "2026-03-25 16:00:00"
"""
from __future__ import print_function, absolute_import
import csv
import os
import traceback
from datetime import datetime


def _save_csv_from_list(data, filepath, label=''):
    """将 API 返回的 list[dict] 或 list[object] 保存为 CSV"""
    if not data:
        print(f'  {label} 无数据，跳过保存')
        return

    # 提取字段名
    first = data[0]
    if isinstance(first, dict):
        fieldnames = list(first.keys())
        rows = data
    else:
        fieldnames = [k for k in dir(first) if not k.startswith('_') and not callable(getattr(first, k))]
        rows = [{k: getattr(item, k, '') for k in fieldnames} for item in data]

    try:
        with open(filepath, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(rows)
        print(f'[OK] {label} 已保存: {filepath}（{len(rows)} 条）')
    except Exception as e:
        print(f'[ERROR] 保存 {label} CSV 失败: {e}')
        traceback.print_exc()


def query_history(symbols, frequencies, start_time, end_time, output_dir='.'):
    """
    获取历史行情数据

    Args:
        symbols: 股票代码列表，如 ['SZSE.300395', 'SHSE.600000']
        frequencies: 频率列表，如 ['tick', '60s']
        start_time: 开始时间，如 '2026-03-25 09:00:00'
        end_time: 结束时间，如 '2026-03-25 16:00:00'
        output_dir: 输出目录
    """
    from gm.api import history

    date_compact = start_time[:10].replace('-', '')

    print(f'\n历史行情查询')
    print(f'  标的: {symbols}')
    print(f'  频率: {frequencies}')
    print(f'  区间: {start_time} ~ {end_time}')

    for symbol in symbols:
        symbol_short = symbol.split('.')[-1]

        for freq in frequencies:
            print(f'\n  [{symbol}] freq={freq} ...')
            try:
                data = history(
                    symbol=symbol,
                    frequency=freq,
                    start_time=start_time,
                    end_time=end_time,
                    df=False
                )

                count = len(data) if data else 0
                print(f'  返回: {count} 条')

                if data:
                    freq_tag = freq.replace('/', '_')
                    filename = f'history_{symbol_short}_{freq_tag}_{date_compact}.csv'
                    _save_csv_from_list(
                        data,
                        filepath=os.path.join(output_dir, filename),
                        label=f'{symbol} {freq}'
                    )

            except Exception as e:
                print(f'[ERROR] {symbol} freq={freq} 查询失败: {e}')
                traceback.print_exc()

    print(f'\n历史行情查询完成')
