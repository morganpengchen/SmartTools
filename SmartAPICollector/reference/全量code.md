# coding=utf-8
from gm.api import *

# 设置token（需替换为你的实际token）
set_token('your token_id')

def get_all_a_stocks():
    """
    获取全量A股股票代码
    
    参数说明：
    - sec_type1=1010: 股票大类
    - sec_type2=101001: A股细类（可选，用于过滤A股）
    - exchanges: 指定交易所，None表示所有交易所
    - df=True: 返回DataFrame格式
    
    返回：
        包含股票代码和名称的DataFrame
    """
    try:
        # 方法一：获取所有股票（包含B股等）
        stocks = get_symbol_infos(
            sec_type1=1010,      # 股票大类
            sec_type2=0,         # 0表示不区分细类，获取全部股票
            exchanges=None,      # 所有交易所
            df=True
        )
        
        # 方法二：只获取A股（推荐）
        # stocks = get_symbol_infos(
        #     sec_type1=1010,      # 股票大类
        #     sec_type2=101001,    # A股细类
        #     exchanges=None,
        #     df=True
        # )
        
        if stocks is not None and len(stocks) > 0:
            print(f'成功获取 {len(stocks)} 只股票')
            
            # 显示前10只股票信息
            print('\n股票列表样例（前10只）:')
            print(stocks[['symbol', 'sec_name', 'exchange', 'listed_date']].head(10))
            
            # 获取symbol列表
            symbol_list = stocks['symbol'].tolist()
            print(f'\n共获取 {len(symbol_list)} 个symbol代码')
            
            return stocks
        else:
            print('未获取到股票数据')
            return None
            
    except Exception as e:
        print(f'获取股票列表失败: {e}')
        return None

def get_all_a_stocks_by_date(trade_date=None):
    """
    获取指定交易日的A股列表（可过滤停牌和ST股票）
    
    参数：
        trade_date: 交易日期，格式'YYYY-MM-DD'，默认None取最新交易日
    
    返回：
        指定日期的股票列表DataFrame
    """
    try:
        # get_symbols 可以获取指定交易日的股票信息，包含日度数据
        stocks = get_symbols(
            sec_type1=1010,           # 股票大类
            sec_type2=101001,         # A股
            exchanges=None,           # 所有交易所
            skip_suspended=True,      # 跳过停牌股票
            skip_st=True,             # 跳过ST股票
            trade_date=trade_date,    # 指定交易日期
            df=True
        )
        
        if stocks is not None and len(stocks) > 0:
            print(f'成功获取 {len(stocks)} 只A股（日期: {trade_date or "最新"}）')
            
            # 显示前10只股票信息
            print('\n股票列表样例（前10只）:')
            print(stocks[['symbol', 'sec_name', 'exchange', 'pre_close']].head(10))
            
            return stocks
        else:
            print(f'{trade_date} 未获取到股票数据')
            return None
            
    except Exception as e:
        print(f'获取股票列表失败: {e}')
        return None

def main():
    """主函数示例"""
    print('=' * 50)
    print('掘金量化 - 获取全量A股代码示例')
    print('=' * 50)
    
    # 1. 获取所有A股（不区分日期）
    print('\n【1. 获取所有A股基本信息】')
    all_stocks = get_all_a_stocks()
    
    if all_stocks is not None:
        # 获取纯symbol列表
        symbols = all_stocks['symbol'].tolist()
        print(f'\n股票代码列表（前10个）: {symbols[:10]}')
    
    # 2. 获取指定日期的A股（过滤停牌和ST）
    print('\n【2. 获取指定日期A股（过滤停牌和ST）】')
    stocks_by_date = get_all_a_stocks_by_date(trade_date='2024-12-20')
    
    if stocks_by_date is not None:
        # 统计各交易所股票数量
        exchange_counts = stocks_by_date['exchange'].value_counts()
        print(f'\n各交易所股票数量:')
        for exchange, count in exchange_counts.items():
            print(f'  {exchange}: {count}只')

if __name__ == '__main__':
    main()