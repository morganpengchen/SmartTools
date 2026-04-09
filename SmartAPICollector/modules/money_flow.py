# coding=utf-8
"""
资金流向数据查询模块
独立运行，不依赖掘金策略框架 context
输出 CSV 到程序目录
"""
from __future__ import print_function, absolute_import
import csv
import os
import traceback
from datetime import datetime


def _save_csv(rows, fieldnames, filepath, label=''):
    try:
        with open(filepath, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(rows)
        print(f'[OK] {label} 已保存: {filepath}（{len(rows)} 条）')
    except Exception as e:
        print(f'[ERROR] 保存 {label} CSV 失败: {e}')
        traceback.print_exc()


FLOW_FIELDS = [
    'symbol', 'trade_date',
    'main_in', 'main_out', 'main_net_in', 'main_net_in_rate',
    'super_in', 'super_out', 'super_net_in', 'super_net_in_rate',
    'large_in', 'large_out', 'large_net_in', 'large_net_in_rate',
    'mid_in', 'mid_out', 'mid_net_in', 'mid_net_in_rate',
    'small_in', 'small_out', 'small_net_in', 'small_net_in_rate',
]


def _extract_flow(data):
    """从 API 返回对象中提取资金流向字段"""
    if isinstance(data, dict):
        return {k: data.get(k, None) for k in FLOW_FIELDS}
    return {k: getattr(data, k, None) for k in FLOW_FIELDS}


def query_money_flow(symbols, output_dir='.'):
    """
    查询股票资金流向数据（仅针对给定股票列表）

    Args:
        symbols: 需要查询的股票代码列表（龙虎榜股票）
        output_dir: 输出目录
    """
    from gm.api import stk_get_money_flow

    now = datetime.now()
    trade_date_str = now.strftime('%Y-%m-%d')
    trade_date_compact = now.strftime('%Y%m%d')

    print(f'\n查询资金流向，股票列表: {symbols}')
    print(f'查询日期: {trade_date_str}')

    flow_rows = []

    for idx, symbol in enumerate(symbols, 1):
        try:
            print(f'[{idx}/{len(symbols)}] 查询 {symbol} ...')
            data = stk_get_money_flow(symbols=symbol, trade_date=trade_date_str)

            if not data:
                print(f'  {symbol} 无数据')
                continue

            for item in data:
                flow_info = _extract_flow(item)
                flow_rows.append(flow_info)
                main_net = flow_info.get('main_net_in')
                main_rate = flow_info.get('main_net_in_rate')
                print(f'  主力净流入: {main_net if main_net is not None else "N/A"}, '
                      f'净流入率: {main_rate if main_rate is not None else "N/A"}')

        except Exception as e:
            print(f'[ERROR] {symbol} 资金流向查询失败: {e}')
            traceback.print_exc()

    if flow_rows:
        _save_csv(
            rows=flow_rows,
            fieldnames=FLOW_FIELDS,
            filepath=os.path.join(output_dir, f'money_flow_{trade_date_compact}.csv'),
            label='资金流向'
        )

    print(f'\n资金流向查询完成，共 {len(flow_rows)} 条记录')
