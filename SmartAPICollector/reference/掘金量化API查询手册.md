# 掘金量化API查询手册

## 一、Symbol相关

### 1.1 symbol - 标的代码格式

**格式**: `交易所代码.证券代码`

**交易所代码**:
- `SHSE`: 上海证券交易所
- `SZSE`: 深圳证券交易所

**示例**:
```python
'SHSE.600000'  # 浦发银行
'SZSE.000001'  # 平安银行
```

### 1.2 get_symbols - 查询多标的交易信息

**功能**: 获取指定交易日多个标的交易信息，包括基本信息及日度数据

**函数原型**:
```python
get_symbols(sec_type1, sec_type2=None, exchanges=None, symbols=None, 
            skip_suspended=True, skip_st=True, trade_date=None, df=False)
```

**参数说明**:

| 参数名 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|--------|------|
| sec_type1 | int | 是 | - | 证券大类：1010股票、1020基金、1030债券、1040期货、1050期权、1060指数、1070板块 |
| sec_type2 | int | 否 | None | 证券细类（如101001=A股、102001=ETF） |
| exchanges | str/list | 否 | None | 交易所代码，如'SHSE,SZSE' |
| symbols | str/list | 否 | None | 标的代码，如'SHSE.600008,SZSE.000002' |
| skip_suspended | bool | 否 | True | 是否跳过全天停牌 |
| skip_st | bool | 否 | True | 是否跳过ST股票 |
| trade_date | str | 否 | None | 交易日期，格式%Y-%m-%d |
| df | bool | 否 | False | 是否返回DataFrame格式 |

**返回字段**(主要):

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | str | 标的代码 |
| sec_name | str | 标的名称 |
| sec_id | str | 交易所标的代码 |
| exchange | str | 交易所代码 |
| pre_close | float | 昨收价 |
| upper_limit | float | 涨停价 |
| lower_limit | float | 跌停价 |
| listed_date | datetime | 上市日期 |
| is_suspended | bool | 是否停牌 |
| is_st | bool | 是否ST |

**示例**:
```python
from gm.api import *

# 设置token
set_token('your_token')

# 获取指定股票信息
result = get_symbols(
    sec_type1=1010, 
    symbols='SHSE.600000,SZSE.000001', 
    trade_date='2024-01-23'
)

# 获取全A股票代码
all_a_stocks = get_symbols(sec_type1=1010, sec_type2=101001, df=True)

# 获取ETF
etfs = get_symbols(sec_type1=1020, sec_type2=102001, exchanges='SHSE')
```

---

## 二、Context上下文对象

### 2.1 context.now - 当前时间

**返回值**: `datetime.datetime` - 回测模式返回回测时间，实时模式返回本地时间

```python
print(context.now)  # 2024-01-23 09:40:00+08:00
```

### 2.2 context.symbols - 订阅代码集合

**返回值**: `set(str)` - 已订阅的标的代码集合

```python
subscribe(symbols=['SHSE.600519', 'SHSE.600419'], frequency='60s')
print(context.symbols)  # {'SHSE.600519', 'SHSE.600419'}
```

### 2.3 context.data - 数据滑窗

**功能**: 获取订阅的bar或tick滑窗数据

**函数原型**:
```python
context.data(symbol, frequency, count, fields)
```

**参数**:

| 参数名 | 类型 | 说明 |
|--------|------|------|
| symbol | str | 标的代码（单个） |
| frequency | str | 频率（需已订阅） |
| count | int | 滑窗大小（≤subscribe的count） |
| fields | str | 字段，多个用逗号分隔 |

**示例**:
```python
def init(context):
    subscribe(symbols='SHSE.600519', frequency='60s', count=50)

def on_bar(context, bars):
    data = context.data(symbol='SHSE.600519', frequency='60s', count=10)
    print(data.tail())
```

### 2.4 context.account - 账户信息

**功能**: 获取账户资金和持仓信息

**函数原型**:
```python
context.account(account_id=None)
```

**返回值**: `Account` - 账户对象

**示例**:
```python
# 获取资金信息
cash = context.account().cash
print(f'可用资金: {cash.available}')

# 获取所有持仓
positions = context.account().positions()

# 获取指定持仓
position = context.account().position(symbol='SHSE.600519', side=PositionSide_Long)
```

### 2.5 context.parameters - 动态参数

**功能**: 获取所有动态参数（仅实时模式）

**返回值**: `dict` - 动态参数字典

```python
add_parameter(key='k_value', value=80, min=0, max=100, name='k值阈值')
print(context.parameters)
```

### 2.6 context.xxxxx - 自定义属性

**功能**: 存储自定义全局变量

```python
context.my_value = 100000
context.stock_list = ['SHSE.600000', 'SZSE.000001']
```

---

## 三、交易账户查询

### 3.1 Account - 账户对象

**属性**:

| 属性 | 类型 | 说明 |
|------|------|------|
| id | str | 账户ID |
| title | str | 账户标题 |
| cash | Cash | 资金对象 |
| positions() | list[Position] | 所有持仓列表 |
| position(symbol, side) | Position | 指定持仓 |
| status | dict | 账户状态 |

### 3.2 Cash - 资金对象

**属性**:

| 属性 | 类型 | 说明 |
|------|------|------|
| account_id | str | 账号ID |
| nav | float | 总资金 |
| available | float | 可用资金 |
| frozen | float | 持仓占用资金（期货） |
| order_frozen | float | 冻结资金 |
| market_value | float | 市值（股票） |
| balance | float | 资金余额 |
| fpnl | float | 浮动盈亏 |

**示例**:
```python
cash = context.account().cash
print(f'总资产: {cash.nav}')
print(f'可用: {cash.available}')
print(f'市值: {cash.market_value}')
```

### 3.3 Position - 持仓对象

**属性**:

| 属性 | 类型 | 说明 |
|------|------|------|
| symbol | str | 标的代码 |
| volume | int | 持仓量 |
| volume_today | int | 今日买入量 |
| available | int | 可用持仓（可卖） |
| available_today | int | 今日可用量 |
| available_now | int | 当前可用量 |
| vwap | float | 持仓均价 |
| amount | float | 持仓金额 |
| fpnl | float | 持仓浮动盈亏 |
| cost | float | 持仓成本 |
| side | int | 持仓方向 |

**示例**:
```python
positions = context.account().positions()
for pos in positions:
    print(f'{pos.symbol}: 持仓{pos.volume}, 可用{pos.available}, 成本{pos.vwap}')
```

### 3.4 Order - 委托对象

**属性**:

| 属性 | 类型 | 说明 |
|------|------|------|
| cl_ord_id | str | 委托客户端ID |
| order_id | str | 委托柜台ID |
| symbol | str | 标的代码 |
| status | int | 委托状态（1未报/2已报/3已成/4部成/5部撤/6已撤/8拒绝） |
| side | int | 买卖方向（1买/2卖） |
| order_type | int | 委托类型（1限价/2市价） |
| volume | int | 委托量 |
| price | float | 委托价格 |
| filled_volume | int | 已成量 |
| filled_vwap | float | 已成均价 |
| filled_amount | float | 已成金额 |
| ord_rej_reason_detail | str | 拒绝原因 |

### 3.5 get_cash - 查询账户资金

**功能**: 直接查询终端最新资金数据

**函数原型**:
```python
get_cash(account_id=None)
```

**返回值**: `Cash` - 资金对象

**示例**:
```python
cash = get_cash()
print(f'可用资金: {cash.available}')
```

### 3.6 get_position - 查询账户持仓

**功能**: 直接查询终端最新持仓数据

**函数原型**:
```python
get_position(account_id=None)
```

**返回值**: `list[Position]` - 持仓对象列表

**示例**:
```python
positions = get_position()
for pos in positions:
    print(f'{pos.symbol}: {pos.volume}股')
```

---

## 四、行情数据查询

### 4.1 current - 获取最新行情

**功能**: 获取指定标的的最新tick行情

**函数原型**:
```python
current(symbols)
```

**参数**:
- `symbols`: str或list，标的代码

**返回值**: `list[Tick]` - Tick对象列表

**示例**:
```python
# 单个标的
tick = current('SHSE.600000')

# 多个标的
ticks = current(['SHSE.600000', 'SZSE.000001'])
for tick in ticks:
    print(f'{tick.symbol}: {tick.price}')
```

### 4.2 history - 获取历史行情

**功能**: 获取历史bar数据

**函数原型**:
```python
history(symbol, frequency, start_time, end_time, 
        fields='', skip_suspended=True, fill_missing=None,
        adjust=ADJUST_NONE, adjust_end_time='', df=False)
```

**参数**:

| 参数名 | 类型 | 说明 |
|--------|------|------|
| symbol | str | 标的代码（单个） |
| frequency | str | 频率（如'1d', '60s', '5min'） |
| start_time | str | 开始时间 |
| end_time | str | 结束时间 |
| fields | str | 字段列表 |
| adjust | int | 复权方式（ADJUST_NONE/ADJUST_PREV/ADJUST_POST） |
| df | bool | 是否返回DataFrame |

**示例**:
```python
# 获取日线数据
data = history(
    symbol='SHSE.600000', 
    frequency='1d', 
    start_time='2024-01-01 09:00:00',
    end_time='2024-12-31 16:00:00',
    fields='open,high,low,close,volume',
    adjust=ADJUST_PREV,
    df=True
)
print(data.tail())
```

### 4.3 history_n - 获取最近N条bar

**功能**: 获取截止某时刻的最近N条bar数据

**函数原型**:
```python
history_n(symbol, frequency, count, end_time=None, 
          fields='', skip_suspended=True, fill_missing=None,
          adjust=ADJUST_NONE, adjust_end_time='', df=False)
```

**参数**:

| 参数名 | 类型 | 说明 |
|--------|------|------|
| count | int | 数据条数 |
| end_time | str | 结束时间（默认当前） |

**示例**:
```python
# 获取最近100条分钟数据
data = history_n(
    symbol='SHSE.600000',
    frequency='60s',
    count=100,
    fields='close',
    df=True
)
```

### 4.4 subscribe - 订阅实时行情

**功能**: 订阅标的行情，触发事件回调

**函数原型**:
```python
subscribe(symbols, frequency='tick', count=0, 
          wait_group=False, unsubscribe_previous=True)
```

**参数**:

| 参数名 | 类型 | 说明 |
|--------|------|------|
| symbols | str/list | 标的代码 |
| frequency | str | 频率（tick/60s/300s/1d等） |
| count | int | 数据窗口大小 |
| wait_group | bool | 是否等待全部到齐 |

**示例**:
```python
def init(context):
    # 订阅1分钟bar
    subscribe(symbols='SHSE.600000', frequency='60s', count=100)
    
    # 订阅多标的
    subscribe(symbols=['SHSE.600000', 'SZSE.000001'], 
              frequency='1d', wait_group=True)
```

---

## 五、通用数据函数（免费）

### 5.1 get_instruments - 获取标的基础信息

**功能**: 查询标的基础信息

**函数原型**:
```python
get_instruments(symbols=None, exchanges=None, sec_types=None, 
                names=None, fields='', df=False)
```

**返回字段**:
- symbol, sec_id, sec_name, exchange, sec_type
- listed_date, delisted_date, is_suspended
- price_tick, multiplier

**示例**:
```python
# 获取单个标的信息
info = get_instruments(symbols='SHSE.600000')

# 获取所有上交所股票
stocks = get_instruments(exchanges='SHSE', sec_types=1, df=True)
```

### 5.2 get_trading_dates - 获取交易日

**功能**: 获取指定时间段的交易日列表

**函数原型**:
```python
get_trading_dates(exchange, start_date, end_date)
```

**示例**:
```python
dates = get_trading_dates('SHSE', '2024-01-01', '2024-12-31')
print(f'交易日数量: {len(dates)}')
```

### 5.3 get_previous_trading_date - 获取前一个交易日

**函数原型**:
```python
get_previous_trading_date(exchange, date)
```

**示例**:
```python
prev_date = get_previous_trading_date('SHSE', '2024-01-23')
```

### 5.4 get_next_trading_date - 获取下一个交易日

**函数原型**:
```python
get_next_trading_date(exchange, date)
```

---

## 六、股票财务数据及基础数据（免费）

### 6.1 get_fundamentals - 获取财务数据

**功能**: 查询财务数据和基本面数据

**函数原型**:
```python
get_fundamentals(table, symbols=None, start_date=None, 
                 end_date=None, fields='', df=False)
```

**table参数**:
- `trading_derivative_indicator`: 交易衍生指标（PE、PB、PS等）
- `financial_indicator`: 财务指标
- `income_statement`: 利润表
- `balance_sheet`: 资产负债表
- `cash_flow_statement`: 现金流量表

**示例**:
```python
# 获取PE、PB数据
data = get_fundamentals(
    table='trading_derivative_indicator',
    symbols='SHSE.600000',
    start_date='2024-01-01',
    end_date='2024-12-31',
    fields='PETTM,PB',
    df=True
)
```

### 6.2 get_history_instruments - 获取历史标的信息

**功能**: 获取指定时间段内标的的历史信息变化

**函数原型**:
```python
get_history_instruments(symbols, start_date, end_date, df=False)
```

**返回字段**: 包含每个交易日的涨跌停价、复权因子等

**示例**:
```python
# 回测模式下高效获取数据
def init(context):
    instruments = get_history_instruments(
        symbols='SHSE.600000',
        start_date=context.backtest_start_time,
        end_date=context.backtest_end_time
    )
    # 建立索引字典
    context.ins_dict = {(i.symbol, i.trade_date.date()): i for i in instruments}

def on_bar(context, bars):
    info = context.ins_dict[(bars[0].symbol, bars[0].eob.date())]
    print(f'涨停价: {info.upper_limit}')
```

---

## 七、交易相关查询函数

### 7.1 get_orders - 查询委托

**功能**: 查询当前所有委托

**函数原型**:
```python
get_orders(account_id=None)
```

**返回值**: `list[Order]` - 委托对象列表

**示例**:
```python
orders = get_orders()
for order in orders:
    if order.status == 1:  # 未报
        print(f'未报委托: {order.symbol} {order.volume}股')
```

### 7.2 get_unfinished_orders - 查询未完成委托

**功能**: 查询所有未完成的委托（未报、已报、部成）

**函数原型**:
```python
get_unfinished_orders(account_id=None)
```

**示例**:
```python
unfinished = get_unfinished_orders()
print(f'未完成委托数: {len(unfinished)}')
```

### 7.3 get_execution_reports - 查询成交回报

**功能**: 查询委托的执行回报

**函数原型**:
```python
get_execution_reports(account_id=None)
```

**返回值**: `list[ExecRpt]` - 回报对象列表

**示例**:
```python
reports = get_execution_reports()
for rpt in reports:
    print(f'{rpt.symbol} 成交{rpt.volume}股 @{rpt.price}')
```

---

## 八、数据结构

### 8.1 Tick - Tick对象

**主要字段**:

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | str | 标的代码 |
| price | float | 最新价 |
| open | float | 日开盘价 |
| high | float | 日最高价 |
| low | float | 日最低价 |
| cum_volume | long | 成交总量 |
| cum_amount | float | 成交总额 |
| quotes | list[dict] | 买卖5档/10档报价 |
| created_at | datetime | 创建时间 |

**quotes结构**:
```python
{
    'bid_p': float,  # 买价
    'bid_v': int,    # 买量
    'ask_p': float,  # 卖价
    'ask_v': int     # 卖量
}
```

### 8.2 Bar - Bar对象

**主要字段**:

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | str | 标的代码 |
| frequency | str | 频率 |
| open | float | 开盘价 |
| close | float | 收盘价 |
| high | float | 最高价 |
| low | float | 最低价 |
| volume | long | 成交量 |
| amount | float | 成交额 |
| bob | datetime | bar开始时间 |
| eob | datetime | bar结束时间 |

---

## 九、运行模式

### 9.1 MODE_BACKTEST - 回测模式

```python
run(strategy_id='xxx',
    filename='main.py',
    mode=MODE_BACKTEST,
    token='your_token',
    backtest_start_time='2024-01-01 09:00:00',
    backtest_end_time='2024-12-31 16:00:00',
    backtest_adjust=ADJUST_PREV,
    backtest_initial_cash=1000000,
    backtest_commission_ratio=0.0001,
    backtest_slippage_ratio=0.0001)
```

### 9.2 MODE_LIVE - 实时模式

```python
run(strategy_id='xxx',
    filename='main.py',
    mode=MODE_LIVE,
    token='your_token')
```

---

## 十、常用常量

### 10.1 OrderSide - 买卖方向
- `OrderSide_Buy = 1`: 买入
- `OrderSide_Sell = 2`: 卖出

### 10.2 OrderType - 委托类型
- `OrderType_Limit = 1`: 限价单
- `OrderType_Market = 2`: 市价单

### 10.3 PositionEffect - 开平标志
- `PositionEffect_Open = 1`: 开仓
- `PositionEffect_Close = 2`: 平仓

### 10.4 PositionSide - 持仓方向
- `PositionSide_Long = 1`: 多头
- `PositionSide_Short = 2`: 空头

### 10.5 复权方式
- `ADJUST_NONE`: 不复权
- `ADJUST_PREV`: 前复权
- `ADJUST_POST`: 后复权

---

## 附录：完整示例

参见同目录下的 `api_examples.py` 文件
