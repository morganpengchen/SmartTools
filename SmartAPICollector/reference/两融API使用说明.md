# 两融（信用交易）API使用说明

## 功能概述

本模块提供两个核心两融API的调用功能：

1. **担保品证券查询** (`credit_get_collateral_instruments`)
2. **标的证券查询** (`credit_get_borrowable_instruments`)

## 快速开始

### 方式1：独立测试脚本

直接运行测试脚本，快速验证API功能：

```bash
python test_credit_api.py
```

### 方式2：集成到主程序

两融数据查询已集成到主程序 `main.py` 中，作为第六层数据查询：

```bash
python main.py
```

执行后会自动：
1. 查询担保品证券信息
2. 查询标的证券信息
3. 生成JSON和CSV两种格式的数据文件

## API详细说明

### 1. 担保品证券查询

**API函数**: `credit_get_collateral_instruments(account_id='', df=False)`

**功能**: 查询可作为担保品的证券列表及折算率

**返回数据结构**:

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | str | 证券代码（如 SHSE.010107） |
| pledge_rate | float | 折算率（如 0.9 表示90%） |

**数据示例**:
```
symbol      pledge_rate
----------- -----------
SHSE.010107  0.9
SHSE.010303  0.9
SHSE.010502  0.8
...          ...
```

**输出文件**:
- `credit_collateral_instruments_YYYYMMDD_HHMMSS.json`
- `credit_collateral_instruments_YYYYMMDD_HHMMSS.csv`

**使用场景**:
- 担保品管理：确定哪些证券可以作为担保品
- 折算率监控：计算担保品价值
- 风控管理：评估担保品质量

### 2. 标的证券查询

**API函数**: `credit_get_borrowable_instruments(position_src, account_id='', df=False)`

**参数说明**:
- `position_src`: 头寸来源，PositionSrc_L1 = 1
- `account_id`: 账户ID，默认为空字符串
- `df`: 是否返回DataFrame格式，默认False

**功能**: 查询可融资融券的证券列表及保证金比例

**返回数据结构**:

| 字段 | 类型 | 说明 |
|------|------|------|
| symbol | str | 证券代码（如 SHSE.510050） |
| margin_rate_for_cash | float | 融资保证金比例（如 1.0 表示100%） |
| margin_rate_for_security | float | 融券保证金比例（如 0.6 表示60%） |

**数据示例**:
```
symbol      margin_rate_for_cash margin_rate_for_security
----------- -------------------- ------------------------
SHSE.510050  1.0                  0.6
SHSE.510160  1.0                  0.6
SHSE.510300  1.0                  0.6
...          ...                  ...
```

**输出文件**:
- `credit_borrowable_instruments_YYYYMMDD_HHMMSS.json`
- `credit_borrowable_instruments_YYYYMMDD_HHMMSS.csv`

**使用场景**:
- 融资融券策略：确定可融资融券的证券池
- 保证金计算：根据保证金比例计算所需保证金
- 风控管理：监控保证金比例变化

## 代码示例

### 独立调用示例

```python
from gm.api import *
from credit_query import query_all_credit_data

def init(context):
    # 调用两融数据查询
    credit_data = query_all_credit_data(context)
    
    # 获取担保品数据
    collateral_list = credit_data['collateral']
    print(f'担保品证券数量: {len(collateral_list)}')
    
    # 获取标的证券数据
    borrowable_list = credit_data['borrowable']
    print(f'标的证券数量: {len(borrowable_list)}')

if __name__ == '__main__':
    run(strategy_id='your_strategy_id',
        filename='main.py',
        mode=MODE_BACKTEST,
        token='your_token',
        ...)
```

### 分别调用示例

```python
from gm.api import *
from credit_query import (
    query_credit_collateral_instruments,
    query_credit_borrowable_instruments
)

def init(context):
    # 获取账户ID
    account = context.account()
    account_id = account.id if account else ''
    
    # 只查询担保品
    collateral_data = query_credit_collateral_instruments(
        context, 
        account_id=account_id
    )
    
    # 只查询标的证券
    borrowable_data = query_credit_borrowable_instruments(
        context,
        position_src=1,  # PositionSrc_L1
        account_id=account_id
    )
```

## 数据文件说明

### JSON格式

完整的数据结构，包含查询时间、数据数量和详细数据：

```json
{
  "query_time": "2026-02-24 14:50:00",
  "data_count": 1500,
  "data": [
    {
      "symbol": "SHSE.010107",
      "pledge_rate": 0.9
    },
    ...
  ]
}
```

### CSV格式

适合Excel打开，包含表头的纯数据文件：

```csv
symbol,pledge_rate
SHSE.010107,0.9
SHSE.010303,0.9
...
```

或

```csv
symbol,margin_rate_for_cash,margin_rate_for_security
SHSE.510050,1.0,0.6
SHSE.510160,1.0,0.6
...
```

## 注意事项

1. **API权限**: 需要确保掘金账户有两融数据查询权限
2. **账户类型**: 仅信用账户可查询完整数据
3. **数据更新**: 数据会定期更新，建议定时查询
4. **文件命名**: 文件名包含时间戳，避免覆盖历史数据
5. **数据量**: 担保品和标的证券数量可能较大（数百至数千条）

## 常见问题

### Q1: 如何判断某只股票可以融资？
A: 查询标的证券列表，检查该股票的 `margin_rate_for_cash` 字段是否存在且大于0。

### Q2: 折算率0.9是什么意思？
A: 表示该担保品的价值按90%折算。例如，市值100万的担保品，折算后价值为90万。

### Q3: 融资保证金比例1.0是什么意思？
A: 表示融资买入需要100%保证金。例如，融资买入10万股票，需要10万保证金。

### Q4: 如何定期更新数据？
A: 在 `main.py` 的定时任务中调用，或使用操作系统的定时任务（crontab/任务计划程序）。

### Q5: 数据文件过多怎么办？
A: 建议定期清理旧数据，或修改代码仅保留最新一份（删除时间戳）。

## 技术支持

如有问题，请参考：
- 掘金量化官方文档
- 项目README.md
- `credit_query.py` 源码注释
