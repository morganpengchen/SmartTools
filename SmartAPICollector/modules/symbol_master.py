# coding=utf-8
"""
股票主数据模块
合并全量股票代码/名称 + 可融券标记 + 担保品折算率，输出 CSV

数据源：
1. get_symbol_infos(sec_type1=1010) → 全量股票 symbol + sec_name（全集）
2. credit_get_borrowable_instruments() → 可融券标的（存在则标记"是"）
3. credit_get_collateral_instruments() → 担保品折算率 pledge_rate
"""
from __future__ import print_function, absolute_import
import csv
import os
import traceback
from datetime import datetime


MASTER_FIELDS = ['symbol', 'sec_name', 'borrowable', 'pledge_rate']


def _extract(item, key, default=''):
    if isinstance(item, dict):
        return item.get(key, default)
    return getattr(item, key, default)


def build_symbol_master(account_id='', output_dir='.'):
    """
    构建股票主数据 CSV

    逻辑：
    1. get_symbol_infos 获取全量股票（symbol + sec_name）作为全集
    2. credit_get_borrowable_instruments 获取可融券列表，匹配上的标记 borrowable=是
    3. credit_get_collateral_instruments 获取担保品列表，匹配上的填入 pledge_rate

    输出：symbol_master_YYYYMMDD.csv
    """
    from gm.api import (
        get_symbol_infos,
        credit_get_borrowable_instruments,
        credit_get_collateral_instruments,
    )

    ts = datetime.now().strftime('%Y%m%d')

    # ---- 1. 全量股票 ----
    print('\n[1/3] 获取全量股票代码 get_symbol_infos(sec_type1=1010)...')
    try:
        all_symbols = get_symbol_infos(sec_type1=1010)
    except Exception as e:
        print(f'[ERROR] get_symbol_infos 调用失败: {e}')
        traceback.print_exc()
        return

    if not all_symbols:
        print('[ERROR] 未获取到任何股票数据')
        return

    print(f'  全量股票数: {len(all_symbols)}')

    # 构建主字典 symbol → {sec_name, borrowable, pledge_rate}
    master = {}
    for item in all_symbols:
        sym = _extract(item, 'symbol', '')
        name = _extract(item, 'sec_name', '')
        if sym:
            master[sym] = {
                'symbol': sym,
                'sec_name': name,
                'borrowable': '',
                'pledge_rate': '',
            }

    # ---- 2. 可融券标的 ----
    print('\n[2/3] 获取可融券标的 credit_get_borrowable_instruments()...')
    try:
        borrowable_list = credit_get_borrowable_instruments(
            position_src=1, account_id=account_id, df=False
        )
        borrow_count = len(borrowable_list) if borrowable_list else 0
        print(f'  可融券标的数: {borrow_count}')

        if borrowable_list:
            for item in borrowable_list:
                sym = _extract(item, 'symbol', '')
                if sym in master:
                    master[sym]['borrowable'] = '是'
    except Exception as e:
        print(f'[ERROR] credit_get_borrowable_instruments 调用失败: {e}')
        traceback.print_exc()

    # ---- 3. 担保品折算率 ----
    print('\n[3/3] 获取担保品折算率 credit_get_collateral_instruments()...')
    try:
        collateral_list = credit_get_collateral_instruments(
            account_id=account_id, df=False
        )
        coll_count = len(collateral_list) if collateral_list else 0
        print(f'  担保品证券数: {coll_count}')

        if collateral_list:
            for item in collateral_list:
                sym = _extract(item, 'symbol', '')
                rate = _extract(item, 'pledge_rate', '')
                if sym in master:
                    master[sym]['pledge_rate'] = rate
    except Exception as e:
        print(f'[ERROR] credit_get_collateral_instruments 调用失败: {e}')
        traceback.print_exc()

    # ---- 输出 CSV ----
    rows = sorted(master.values(), key=lambda x: x['symbol'])
    filepath = os.path.join(output_dir, f'symbol_master_{ts}.csv')
    try:
        with open(filepath, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=MASTER_FIELDS, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(rows)
        print(f'\n[OK] 股票主数据已保存: {filepath}（{len(rows)} 条）')

        # 统计
        borrow_yes = sum(1 for r in rows if r['borrowable'] == '是')
        has_pledge = sum(1 for r in rows if r['pledge_rate'] != '')
        print(f'  全量: {len(rows)}, 可融券: {borrow_yes}, 有折算率: {has_pledge}')
    except Exception as e:
        print(f'[ERROR] 保存 CSV 失败: {e}')
        traceback.print_exc()
