# 投资日志文件复制工具

## 📋 功能说明

自动将融资账号 (R) 和普通账号 (N) 的投资日志文件复制到目标路径，按日期组织目录结构。

## 🎯 主要特性

- ✅ 支持自定义融资账号和普通账号源路径
- ✅ 自动获取当天日期作为默认 value_date
- ✅ 智能查找最近的日志文件 (如果指定日期无日志)
- ✅ 自动创建按月/按天的目录结构
- ✅ 复制前自动清理目标目录
- ✅ 分别创建 R 和 N 子目录存放对应账号文件

## 📁 目录结构

### 源目录结构
```
D:\Online\20260312\
├── R\                          # 融资账号
│   ├── context_setting.json
│   └── logs\
│       └── strategy_log_20260312_091735_1.txt
└── N\                          # 普通账号
    ├── context_setting.json
    └── logs\
        └── strategy_log_20260312_091735_1.txt
```

### 目标目录结构
```
D:\InvestmentArchive\
└── 202603\                     # 年月 (YYYYMM)
    └── 20260312\               # 日期 (YYYYMMDD)
        ├── R\                  # 融资账号文件
        │   ├── context_setting.json
        │   └── logs\
        │       └── strategy_log_20260312_091735_1.txt
        └── N\                  # 普通账号文件
            ├── context_setting.json
            └── logs\
                └── strategy_log_20260312_091735_1.txt
```

## 🚀 使用方法

### 命令行方式

#### 1. 使用默认日期 (今天)
```bash
python copy_investment_logs.py -r "D:\Online\20260312\R" -n "D:\Online\20260312\N" -t "D:\InvestmentArchive"
```

#### 2. 指定日期
```bash
python copy_investment_logs.py -r "D:\Online\20260312\R" -n "D:\Online\20260312\N" -t "D:\InvestmentArchive" -d 20260312
```

### 参数说明

| 参数 | 说明 | 必需 | 默认值 |
|------|------|------|--------|
| `-r`, `--r-source` | 融资账号源路径 | 是 | - |
| `-n`, `--n-source` | 普通账号源路径 | 是 | - |
| `-t`, `--target` | 目标基础路径 | 是 | - |
| `-d`, `--date` | 分析日期 (YYYYMMDD) | 否 | 今天 |

### Python 代码方式

```python
from copy_investment_logs import InvestmentLogCopier

# 创建复制器
copier = InvestmentLogCopier(
    r_source_path="D:\\Online\\20260312\\R",
    n_source_path="D:\\Online\\20260312\\N",
    target_base_path="D:\\InvestmentArchive",
    value_date="20260312"  # 可选，默认为今天
)

# 执行复制
copier.run()
```

## ⚙️ 配置文件

可以使用 `copy_config.json` 配置文件：

```json
{
  "r_source_path": "D:\\Online\\{DATE}\\R",
  "n_source_path": "D:\\Online\\{DATE}\\N",
  "target_base_path": "D:\\InvestmentArchive",
  "default_value_date": "auto",
  "auto_cleanup": true,
  "copy_context_setting": true,
  "copy_logs": true
}
```

## 📝 日志文件命名规则

日志文件格式：`strategy_log_{日期}_{时间}_{序号}.txt`

示例：
- `strategy_log_20260312_091735_1.txt`
  - 日期：20260312
  - 启动时间：09:17:35
  - 序号：1

## ⚠️ 注意事项

1. **目录清理**: 每次复制前会自动清理目标目录中的现有文件
2. **日期查找**: 如果指定日期无日志，会自动查找最近的日志文件
3. **目录创建**: 如果目标目录已存在，不会报错，直接复用
4. **文件覆盖**: 同名文件会被新文件覆盖

## 🔍 执行流程

```
1. 初始化
   ↓
2. 查找实际日期 (优先 value_date，其次最近日期)
   ↓
3. 构建目标路径 (YYYYMM/DD/)
   ↓
4. 创建 R 和 N 子目录
   ↓
5. 清理目标目录中的现有文件
   ↓
6. 复制 context_setting.json
   ↓
7. 复制 logs 目录下的日志文件
   ↓
8. 完成
```

## 📊 输出示例

```
============================================================
投资日志文件复制工具
============================================================

[初始化] 分析日期：20260312
[初始化] 融资账号源路径：D:\Online\20260312\R
[初始化] 普通账号源路径：D:\Online\20260312\N
[初始化] 目标基础路径：D:\InvestmentArchive

[日期检查] R: 找到 20260312 的日志
[日期检查] N: 找到 20260312 的日志

[确定日期] 使用日期：20260312
[目标路径] D:\InvestmentArchive\202603\20260312

[目录创建] R 目录：D:\InvestmentArchive\202603\20260312\R
[目录创建] N 目录：D:\InvestmentArchive\202603\20260312\N

[清理] 清理目标目录...
[清理] 删除文件：context_setting.json
[清理] 删除目录：logs

[复制] 开始复制文件...

[融资账号 R]
[复制] context_setting.json -> D:\InvestmentArchive\202603\20260312\R
[复制] strategy_log_20260312_091735_1.txt -> D:\InvestmentArchive\202603\20260312\R\logs

[普通账号 N]
[复制] context_setting.json -> D:\InvestmentArchive\202603\20260312\N
[复制] strategy_log_20260312_091735_1.txt -> D:\InvestmentArchive\202603\20260312\N\logs

============================================================
复制完成!
============================================================
```

---

**版本**: v1.0  
**创建日期**: 2026-03-13  
**维护者**: investment-daily-analyzer
