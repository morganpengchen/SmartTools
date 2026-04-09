# coding=utf-8
"""
API采集主调度模块
根据 config.json 开关，按需调用各数据采集模块
独立运行，不依赖掘金策略框架
"""
from __future__ import print_function, absolute_import
from utils.path_helper import load_config, get_output_dir


def collect_all():
    """
    主采集入口
    根据配置按需执行各模块数据采集，错误单独记录不中断整体流程

    调用结构：
    1. credit       - 两融数据（担保品/可借入证券）→ CSV
    2. dragon_tiger - 龙虎榜异动股 → CSV
    3. money_flow   - 资金流向（依赖 dragon_tiger 结果）→ CSV

    Returns:
        list: 运行期间收集到的错误信息列表（空列表表示全部成功）
    """
    errors = []
    cfg = load_config()
    output_dir = get_output_dir()
    account_id = cfg.get('account_id', '')
    credit_account_id = cfg.get('credit_account_id', '')

    print(f'\n[SmartAPICollector] 输出目录: {output_dir}')

    stock_symbols = []

    # ===== 股票主数据（使用两融账号查询可融券和担保品）=====
    if cfg.get('symbol_master', False):
        print('\n【采集：股票主数据】')
        try:
            from modules.symbol_master import build_symbol_master
            build_symbol_master(credit_account_id, output_dir)
        except Exception as e:
            msg = f'股票主数据采集失败: {e}'
            print(f'[ERROR] {msg}')
            errors.append(msg)
    else:
        print('\n【跳过：股票主数据（config: symbol_master=false）】')

    # ===== 两融数据（使用两融账号）=====
    if cfg.get('credit', False):
        print('\n【采集：两融数据】')
        try:
            from modules.credit_query import query_all_credit_data
            query_all_credit_data(credit_account_id, output_dir)
        except Exception as e:
            msg = f'两融数据采集失败: {e}'
            print(f'[ERROR] {msg}')
            errors.append(msg)
    else:
        print('\n【跳过：两融数据（config: credit=false）】')

    # ===== 龙虎榜数据 =====
    if cfg.get('dragon_tiger', False):
        print('\n【采集：龙虎榜数据】')
        try:
            from modules.dragon_tiger import query_abnor_change_stocks
            stock_symbols = query_abnor_change_stocks(output_dir)
        except Exception as e:
            msg = f'龙虎榜数据采集失败: {e}'
            print(f'[ERROR] {msg}')
            errors.append(msg)
    else:
        print('\n【跳过：龙虎榜数据（config: dragon_tiger=false）】')

    # ===== 资金流向数据（依赖龙虎榜） =====
    if cfg.get('money_flow', False):
        print('\n【采集：资金流向数据】')
        if stock_symbols:
            try:
                from modules.money_flow import query_money_flow
                query_money_flow(stock_symbols, output_dir)
            except Exception as e:
                msg = f'资金流向数据采集失败: {e}'
                print(f'[ERROR] {msg}')
                errors.append(msg)
        else:
            print('无龙虎榜股票，跳过资金流向采集')
    else:
        print('\n【跳过：资金流向数据（config: money_flow=false）】')

    # ===== 历史行情数据 =====
    if cfg.get('history', False):
        print('\n【采集：历史行情数据】')
        try:
            from modules.history_data import query_history
            query_history(
                symbols=cfg.get('history_symbols', []),
                frequencies=cfg.get('history_frequencies', ['1d']),
                start_time=cfg.get('history_start', ''),
                end_time=cfg.get('history_end', ''),
                output_dir=output_dir,
            )
        except Exception as e:
            msg = f'历史行情数据采集失败: {e}'
            print(f'[ERROR] {msg}')
            errors.append(msg)
    else:
        print('\n【跳过：历史行情数据（config: history=false）】')

    # ===== 行情数据入库（DuckDB） =====
    if cfg.get('market_db', False):
        print('\n【采集入库：行情数据 → DuckDB】')
        try:
            from modules.market_db import collect_to_db
            result = collect_to_db(
                symbols=cfg.get('market_db_symbols', []),
                frequencies=cfg.get('market_db_frequencies', ['60s']),
                db_path=cfg.get('market_db_path'),
                tick_lookback_days=cfg.get('market_db_tick_lookback_days', 60),
                bar_lookback_months=cfg.get('market_db_bar_lookback_months', 6),
                credit_account_id=credit_account_id,
            )
            if result.get('errors'):
                for e in result['errors']:
                    errors.append(f'DuckDB: {e}')
        except Exception as e:
            msg = f'行情数据入库失败: {e}'
            print(f'[ERROR] {msg}')
            errors.append(msg)
    else:
        print('\n【跳过：行情数据入库（config: market_db=false）】')

    return errors
