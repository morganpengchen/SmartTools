# coding=utf-8
"""
两融（信用交易）数据查询模块
独立运行，不依赖掘金策略框架 context
输出 CSV 到程序目录
"""
from __future__ import print_function, absolute_import
from gm.api import credit_get_collateral_instruments, credit_get_borrowable_instruments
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


def query_credit_collateral_instruments(account_id=''):
    """查询担保品证券列表及折算率"""
    print('\n查询担保品证券 (credit_get_collateral_instruments)')
    try:
        data = credit_get_collateral_instruments(account_id=account_id, df=False)
        count = len(data) if data else 0
        print(f'返回数量: {count}，时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
        if not data:
            return []
        result = []
        for item in data:
            result.append({
                'symbol':      item.get('symbol', '') if isinstance(item, dict) else getattr(item, 'symbol', ''),
                'pledge_rate': item.get('pledge_rate', 0.0) if isinstance(item, dict) else getattr(item, 'pledge_rate', 0.0),
            })
        return result
    except Exception as e:
        print(f'[ERROR] 担保品查询失败: {e}')
        traceback.print_exc()
        return []


def query_credit_borrowable_instruments(account_id='', position_src=1):
    """查询可融资融券标的证券列表及保证金比例"""
    print('\n查询标的证券 (credit_get_borrowable_instruments)')
    try:
        data = credit_get_borrowable_instruments(
            position_src=position_src, account_id=account_id, df=False
        )
        count = len(data) if data else 0
        print(f'返回数量: {count}，时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
        if not data:
            return []
        result = []
        for item in data:
            result.append({
                'symbol':                   item.get('symbol', '') if isinstance(item, dict) else getattr(item, 'symbol', ''),
                'margin_rate_for_cash':     item.get('margin_rate_for_cash', 0.0) if isinstance(item, dict) else getattr(item, 'margin_rate_for_cash', 0.0),
                'margin_rate_for_security': item.get('margin_rate_for_security', 0.0) if isinstance(item, dict) else getattr(item, 'margin_rate_for_security', 0.0),
            })
        return result
    except Exception as e:
        print(f'[ERROR] 标的证券查询失败: {e}')
        traceback.print_exc()
        return []


def query_all_credit_data(account_id='', output_dir='.'):
    """两融数据入口：查询担保品 + 标的证券，结果保存为 CSV"""
    print('\n' + '='*60)
    print('开始查询两融数据')
    print('='*60)

    ts = datetime.now().strftime('%Y%m%d_%H%M%S')

    collateral = query_credit_collateral_instruments(account_id)
    if collateral:
        _save_csv(
            collateral,
            fieldnames=['symbol', 'pledge_rate'],
            filepath=os.path.join(output_dir, f'credit_collateral_{ts}.csv'),
            label='担保品证券'
        )

    borrowable = query_credit_borrowable_instruments(account_id)
    if borrowable:
        _save_csv(
            borrowable,
            fieldnames=['symbol', 'margin_rate_for_cash', 'margin_rate_for_security'],
            filepath=os.path.join(output_dir, f'credit_borrowable_{ts}.csv'),
            label='标的证券'
        )

    print(f'\n两融查询完成 — 担保品: {len(collateral)} 条，标的证券: {len(borrowable)} 条')
