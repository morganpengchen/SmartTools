# coding=utf-8
"""
龙虎榜（异动股）数据查询模块
独立运行，不依赖掘金策略框架 context
输出 CSV 到程序目录

API: stk_abnor_change_stocks(symbols=None, change_types=None, trade_date=None, fields=None, df=False)
"""
from __future__ import print_function, absolute_import
import csv
import os
import traceback
from datetime import datetime


# 龙虎榜返回的全部字段
ABNOR_FIELDS = [
    'symbol', 'trade_date', 'change_type', 'change_type_name',
    'abnor_start_date', 'abnor_end_date',
    'close', 'cum_volume', 'cum_amount',
    'prc_change_rate', 'avg_turn_rate', 'stat_value',
]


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


def _extract(item, key, default=''):
    """从 dict 或对象中提取字段"""
    if isinstance(item, dict):
        return item.get(key, default)
    return getattr(item, key, default)


def query_abnor_change_stocks(output_dir='.'):
    """
    查询龙虎榜数据
    1. 调用 stk_abnor_change_stocks 获取上榜股票列表（全量字段）→ CSV
    2. 调用 stk_active_stock_top10_shszhk_info 查询营业部信息 → CSV

    Returns:
        list: 龙虎榜股票代码列表（用于后续资金流向查询）
    """
    stock_symbols = []

    from gm.api import stk_abnor_change_stocks, stk_active_stock_top10_shszhk_info

    now = datetime.now()
    trade_date_str = now.strftime('%Y-%m-%d')
    trade_date_compact = now.strftime('%Y%m%d')

    print(f'\n调用 stk_abnor_change_stocks(trade_date="{trade_date_str}", df=False)')

    # 1. 龙虎榜股票列表（全量字段）
    abnor_stocks = stk_abnor_change_stocks(
        symbols=None,
        change_types=None,
        trade_date=trade_date_str,
        fields=None,
        df=False
    )
    count = len(abnor_stocks) if abnor_stocks else 0
    print(f'返回数量: {count}')

    if not abnor_stocks:
        print(f'{trade_date_str} 无龙虎榜数据')
        return stock_symbols

    abnor_rows = []
    for idx, stock in enumerate(abnor_stocks, 1):
        row = {field: _extract(stock, field) for field in ABNOR_FIELDS}

        symbol = row.get('symbol')
        if symbol:
            stock_symbols.append(symbol)
            abnor_rows.append(row)
            print(f'  [{idx}] {symbol} '
                  f'类型:{row["change_type"]}({row["change_type_name"]}) '
                  f'收盘:{row["close"]} '
                  f'涨跌幅:{row["prc_change_rate"]}% '
                  f'成交额:{row["cum_amount"]}')

    _save_csv(
        rows=abnor_rows,
        fieldnames=ABNOR_FIELDS,
        filepath=os.path.join(output_dir, f'abnor_change_stocks_{trade_date_compact}.csv'),
        label='龙虎榜股票'
    )

    # 2. 营业部信息
    if stock_symbols:
        print(f'\n调用 stk_active_stock_top10_shszhk_info(trade_date="{trade_date_str}", df=False)')
        try:
            branch_data = stk_active_stock_top10_shszhk_info(
                trade_date=trade_date_str, df=False
            )
            if branch_data and len(branch_data) > 0:
                branch_rows = []
                for item in branch_data:
                    if isinstance(item, dict):
                        row = {k: item.get(k, '') for k in item.keys()}
                    else:
                        row = {k: getattr(item, k, '') for k in vars(item) if not k.startswith('_')}
                    branch_rows.append(row)

                if branch_rows:
                    _save_csv(
                        rows=branch_rows,
                        fieldnames=list(branch_rows[0].keys()),
                        filepath=os.path.join(output_dir, f'active_stock_top10_branch_{trade_date_compact}.csv'),
                        label='营业部活跃股Top10'
                    )
            else:
                print('  营业部信息无数据')
        except Exception as e:
            print(f'[ERROR] 营业部信息查询失败: {e}')
            traceback.print_exc()

    print(f'\n龙虎榜查询完成，共 {len(stock_symbols)} 只上榜股票')
    return stock_symbols
