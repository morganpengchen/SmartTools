# coding=utf-8
"""
掘金量化API示例集合
涵盖所有常用查询类API的使用示例
"""
from __future__ import print_function, absolute_import
from gm.api import *


# ============================================================================
# 一、Symbol相关查询
# ============================================================================

def example_get_symbols():
    """示例：查询股票信息"""
    print("\n" + "="*60)
    print("一、Symbol查询示例")
    print("="*60)
    
    # 1. 查询指定股票的基本信息
    print("\n1.1 查询指定股票")
    result = get_symbols(
        sec_type1=1010,  # 股票
        symbols='SHSE.600000,SZSE.000001',
        trade_date='2024-01-23'
    )
    for item in result:
        print(f"  {item['symbol']}: {item['sec_name']}, 昨收={item['pre_close']}, "
              f"涨停={item['upper_limit']}, 跌停={item['lower_limit']}")
    
    # 2. 查询全A股票代码
    print("\n1.2 查询全A股票（前10个）")
    all_stocks = get_symbols(
        sec_type1=1010,  # 股票
        sec_type2=101001,  # A股
        df=True
    )
    print(f"  总数: {len(all_stocks)}")
    print(all_stocks[['symbol', 'sec_name']].head(10))
    
    # 3. 查询上交所ETF
    print("\n1.3 查询上交所ETF")
    etfs = get_symbols(
        sec_type1=1020,  # 基金
        sec_type2=102001,  # ETF
        exchanges='SHSE'
    )
    print(f"  ETF数量: {len(etfs)}")
    for etf in etfs[:5]:
        print(f"  {etf['symbol']}: {etf['sec_name']}")


# ============================================================================
# 二、Context上下文相关
# ============================================================================

def example_context_usage():
    """示例：Context对象使用（在策略回调中使用）"""
    print("\n" + "="*60)
    print("二、Context使用示例（需在策略中运行）")
    print("="*60)
    
    print("""
def init(context):
    # 设置自定义属性
    context.stock_pool = ['SHSE.600000', 'SZSE.000001']
    context.ma_period = 20
    
    # 订阅行情
    subscribe(symbols=context.stock_pool, frequency='60s', count=100)
    print(f'当前时间: {context.now}')
    print(f'订阅代码: {context.symbols}')

def on_bar(context, bars):
    # 获取数据滑窗
    data = context.data(
        symbol=bars[0]['symbol'],
        frequency='60s',
        count=context.ma_period
    )
    
    # 获取账户信息
    cash = context.account().cash
    print(f'可用资金: {cash.available}')
    
    # 获取持仓
    positions = context.account().positions()
    for pos in positions:
        print(f'{pos.symbol}: {pos.volume}股')
    """)


# ============================================================================
# 三、交易账户查询
# ============================================================================

def example_account_query():
    """示例：账户查询（需在策略中使用）"""
    print("\n" + "="*60)
    print("三、账户查询示例")
    print("="*60)
    
    print("""
# 在策略中使用
def algo(context):
    # 3.1 查询资金信息
    cash = context.account().cash
    print(f'总资产: {cash.nav}')
    print(f'可用资金: {cash.available}')
    print(f'市值: {cash.market_value}')
    print(f'浮动盈亏: {cash.fpnl}')
    
    # 3.2 查询所有持仓
    positions = context.account().positions()
    print(f'\\n持仓数量: {len(positions)}')
    for pos in positions:
        print(f'{pos.symbol}:')
        print(f'  持仓量: {pos.volume}')
        print(f'  可用: {pos.available}')
        print(f'  成本: {pos.vwap}')
        print(f'  浮盈: {pos.fpnl}')
    
    # 3.3 查询指定持仓
    pos = context.account().position(
        symbol='SHSE.600000',
        side=PositionSide_Long
    )
    if pos:
        print(f'\\n浦发银行持仓: {pos.volume}股')
    
    # 3.4 直接查询（不依赖context更新）
    cash_direct = get_cash()
    positions_direct = get_position()
    """)


# ============================================================================
# 四、行情数据查询
# ============================================================================

def example_market_data():
    """示例：行情数据查询"""
    print("\n" + "="*60)
    print("四、行情数据查询示例")
    print("="*60)
    
    # 4.1 获取最新行情
    print("\n4.1 获取最新Tick")
    ticks = current(['SHSE.600000', 'SZSE.000001'])
    for tick in ticks:
        print(f"  {tick['symbol']}: 最新价={tick['price']}, "
              f"成交量={tick['cum_volume']}, 时间={tick['created_at']}")
    
    # 4.2 获取历史日线数据
    print("\n4.2 获取历史日线（最近5天）")
    data = history(
        symbol='SHSE.600000',
        frequency='1d',
        start_time='2024-01-15 09:00:00',
        end_time='2024-01-23 16:00:00',
        fields='open,high,low,close,volume',
        adjust=ADJUST_PREV,
        df=True
    )
    print(data)
    
    # 4.3 获取最近N条数据
    print("\n4.3 获取最近10根1分钟K线")
    data_n = history_n(
        symbol='SHSE.600000',
        frequency='60s',
        count=10,
        fields='close,volume',
        df=True
    )
    print(data_n.tail())
    
    # 4.4 订阅实时行情（在init中使用）
    print("\n4.4 订阅行情示例")
    print("""
def init(context):
    # 订阅单标的
    subscribe(symbols='SHSE.600000', frequency='60s', count=100)
    
    # 订阅多标的，等待全部到齐
    subscribe(
        symbols=['SHSE.600000', 'SZSE.000001'],
        frequency='1d',
        count=50,
        wait_group=True
    )
    
def on_bar(context, bars):
    for bar in bars:
        print(f'{bar.symbol}: {bar.close}')
    """)


# ============================================================================
# 五、通用数据查询（免费）
# ============================================================================

def example_general_data():
    """示例：通用数据查询"""
    print("\n" + "="*60)
    print("五、通用数据查询示例")
    print("="*60)
    
    # 5.1 获取标的基础信息
    print("\n5.1 获取标的信息")
    instruments = get_instruments(symbols='SHSE.600000')
    info = instruments[0]
    print(f"  代码: {info['symbol']}")
    print(f"  名称: {info['sec_name']}")
    print(f"  上市日期: {info['listed_date']}")
    print(f"  最小变动单位: {info['price_tick']}")
    
    # 5.2 获取交易日列表
    print("\n5.2 获取2024年1月交易日")
    dates = get_trading_dates('SHSE', '2024-01-01', '2024-01-31')
    print(f"  交易日数量: {len(dates)}")
    print(f"  前5个: {dates[:5]}")
    
    # 5.3 获取前后交易日
    print("\n5.3 获取前后交易日")
    test_date = '2024-01-23'
    prev_date = get_previous_trading_date('SHSE', test_date)
    next_date = get_next_trading_date('SHSE', test_date)
    print(f"  {test_date}的前一交易日: {prev_date}")
    print(f"  {test_date}的后一交易日: {next_date}")


# ============================================================================
# 六、财务数据查询（免费）
# ============================================================================

def example_fundamental_data():
    """示例：财务数据查询"""
    print("\n" + "="*60)
    print("六、财务数据查询示例")
    print("="*60)
    
    # 6.1 获取PE、PB等估值指标
    print("\n6.1 获取估值指标")
    data = get_fundamentals(
        table='trading_derivative_indicator',
        symbols='SHSE.600000',
        start_date='2024-01-01',
        end_date='2024-01-23',
        fields='PETTM,PB,PS',
        df=True
    )
    print(data.tail())
    
    # 6.2 获取财务指标
    print("\n6.2 获取财务指标")
    fin_data = get_fundamentals(
        table='financial_indicator',
        symbols='SHSE.600000',
        start_date='2023-01-01',
        end_date='2024-01-23',
        fields='ROEAVG,GROSSPROFITMARGIN',
        df=True
    )
    print(fin_data.tail())
    
    # 6.3 高效获取历史信息（回测使用）
    print("\n6.3 回测中高效获取历史信息")
    print("""
def init(context):
    # 一次性获取回测期间所有信息
    instruments = get_history_instruments(
        symbols='SHSE.600000',
        start_date=context.backtest_start_time,
        end_date=context.backtest_end_time
    )
    # 建立索引
    context.ins_dict = {
        (i.symbol, i.trade_date.date()): i 
        for i in instruments
    }

def on_bar(context, bars):
    # 快速查询
    info = context.ins_dict[(bars[0].symbol, bars[0].eob.date())]
    print(f'涨停价: {info.upper_limit}')
    """)


# ============================================================================
# 七、交易查询
# ============================================================================

def example_trade_query():
    """示例：交易相关查询（需在策略中使用）"""
    print("\n" + "="*60)
    print("七、交易查询示例")
    print("="*60)
    
    print("""
def algo(context):
    # 7.1 查询所有委托
    orders = get_orders()
    for order in orders:
        status_map = {1:'未报', 2:'已报', 3:'已成', 
                      4:'部成', 5:'部撤', 6:'已撤', 8:'拒绝'}
        print(f'{order.symbol}: {status_map[order.status]} '
              f'{order.volume}股 @{order.price}')
    
    # 7.2 查询未完成委托
    unfinished = get_unfinished_orders()
    print(f'\\n未完成委托数: {len(unfinished)}')
    
    # 7.3 查询成交回报
    reports = get_execution_reports()
    for rpt in reports:
        print(f'{rpt.symbol} 成交{rpt.volume}股 @{rpt.price}')
    """)


# ============================================================================
# 八、完整策略示例
# ============================================================================

def init_strategy(context):
    """策略初始化"""
    # 定义股票池
    context.stock_pool = ['SHSE.600000', 'SZSE.000001']
    
    # 订阅行情
    subscribe(symbols=context.stock_pool, frequency='60s', count=100)
    
    # 设置定时任务
    schedule(schedule_func=algo_task, date_rule='1d', time_rule='14:50:00')
    
    print(f'策略初始化完成')
    print(f'当前时间: {context.now}')
    print(f'订阅股票: {context.symbols}')


def algo_task(context):
    """定时任务"""
    print(f'\n{context.now}: 执行定时任务')
    
    # 查询账户信息
    cash = context.account().cash
    print(f'可用资金: {cash.available:.2f}')
    
    # 查询持仓
    positions = context.account().positions()
    print(f'持仓数量: {len(positions)}')
    
    # 查询最新行情
    for symbol in context.stock_pool:
        tick = current(symbol)
        if tick:
            print(f'{symbol}: 最新价={tick[0]["price"]}')


def on_bar_handler(context, bars):
    """Bar数据处理"""
    for bar in bars:
        # 获取历史数据
        data = context.data(
            symbol=bar['symbol'],
            frequency='60s',
            count=20
        )
        
        # 计算指标（这里简单示例）
        if len(data) >= 20:
            ma20 = data['close'].mean()
            current_price = bar['close']
            
            print(f"{bar['symbol']}: 当前价={current_price:.2f}, "
                  f"MA20={ma20:.2f}")


def on_order_status_handler(context, order):
    """委托状态变化"""
    status_map = {
        1: '未报', 2: '已报', 3: '已成', 
        4: '部成', 5: '部撤', 6: '已撤', 8: '拒绝'
    }
    
    print(f'{context.now}: {order["symbol"]} '
          f'{status_map.get(order["status"], "未知")} '
          f'{order["volume"]}股 @{order["price"]}')
    
    if order['status'] == 8:  # 拒绝
        print(f'  拒绝原因: {order["ord_rej_reason_detail"]}')


def on_backtest_finished_handler(context, indicator):
    """回测结束"""
    print('\n' + '='*60)
    print('回测完成')
    print('='*60)
    for key, value in indicator.items():
        print(f'{key}: {value}')


# ============================================================================
# 主程序
# ============================================================================

if __name__ == '__main__':
    """
    运行示例：
    1. 设置token
    2. 运行各个示例函数
    """
    
    # 设置token（需要在掘金终端中获取）
    TOKEN = '8ccde0fef0ab8c78cbd9fe791e57aeb3089fcd3e'
    set_token(TOKEN)
    
    print("="*60)
    print("掘金量化API查询示例集合")
    print("="*60)
    
    # 运行各个示例（非策略模式）
    try:
        example_get_symbols()
        example_market_data()
        example_general_data()
        example_fundamental_data()
    except Exception as e:
        print(f"\n查询示例出错: {e}")
    
    # 显示需要在策略中运行的示例
    example_context_usage()
    example_account_query()
    example_trade_query()
    
    print("\n" + "="*60)
    print("完整策略示例（需要在run中执行）")
    print("="*60)
    print("""
# 回测模式
run(strategy_id='your_strategy_id',
    filename='api_examples.py',
    mode=MODE_BACKTEST,
    token='your_token',
    backtest_start_time='2024-01-01 09:00:00',
    backtest_end_time='2024-01-23 16:00:00',
    backtest_adjust=ADJUST_PREV,
    backtest_initial_cash=1000000,
    backtest_commission_ratio=0.0001,
    backtest_slippage_ratio=0.0001)

# 实时模式
run(strategy_id='your_strategy_id',
    filename='api_examples.py',
    mode=MODE_LIVE,
    token='your_token')
    """)
