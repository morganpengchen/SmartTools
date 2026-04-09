# coding=utf-8
"""
两融API测试脚本
独立测试 credit_get_collateral_instruments 和 credit_get_borrowable_instruments
"""
from __future__ import print_function, absolute_import
from gm.api import *
from credit_query import query_all_credit_data


def init(context):
    """
    策略初始化函数
    直接测试两融API
    """
    print('\n' + '=' * 80)
    print('两融API独立测试')
    print('=' * 80)
    
    # 调用两融数据查询
    query_all_credit_data(context)
    
    print('\n测试完成！')


if __name__ == '__main__':
    """
    测试执行入口
    """
    run(strategy_id='065be669-ec8b-11f0-84cd-00163e3e4f47',
        filename='test_credit_api.py',
        mode=MODE_BACKTEST,
        token='8ccde0fef0ab8c78cbd9fe791e57aeb3089fcd3e',
        backtest_start_time='2020-11-01 08:00:00',
        backtest_end_time='2020-11-01 16:00:00',
        backtest_adjust=ADJUST_PREV,
        backtest_initial_cash=10000,
        backtest_commission_ratio=0.0001,
        backtest_slippage_ratio=0.0001,
        backtest_match_mode=1)
