# updateloadconfig — 配置同步与清理工具

## 功能

| # | 功能 | 开关 | 说明 |
|---|------|------|------|
| 1 | **同步配置** | `enable_sync` | 从 source 最新日期目录复制 `context_setting.json` 到 N/R 目标目录 |
| 2 | **清理日志** | `enable_clean_logs` | 删除 `target*` 下 `Log/` 目录的 `.txt` 文件 + `*holding*` 下 `api_call*.json` 文件 |
| 3 | **清理执行目录** | `enable_clean_exec` | 删除 `execution_folder` 下除 `target*` 和 `*holding*` 外的所有文件/目录 |

## 配置文件 (`updateloadconfig.json`)

```json
{
  "source": "D:\\Online",                  // 配置文件来源根目录（含 YYYYMM/YYYYMMDD/N|R/ 结构）
  "target_n": "D:\\目标\\N",               // N 账户配置复制目标
  "target_r": "D:\\目标\\R",               // R 账户配置复制目标
  "n_holding": "",                         // N_holding 目录路径（暂留）
  "r_holding": "",                         // R_holding 目录路径（暂留）
  "execution_folder": "",                  // 执行目录（clean-logs 和 clean-exec 的工作目录）

  "enable_sync": true,                     // true = 启用同步配置
  "enable_clean_logs": false,              // true = 启用清理日志
  "enable_clean_exec": false               // true = 启用清理执行目录
}
```

## 使用方式

```bash
# 按开关自动执行（默认模式，只运行 enable_*=true 的功能）
python updateloadconfig.py

# 强制执行单个功能（忽略开关）
python updateloadconfig.py sync
python updateloadconfig.py clean-logs
python updateloadconfig.py clean-exec

# 强制执行全部（忽略开关）
python updateloadconfig.py all
```

## 清理规则详情

### clean-logs 清理日志

在 `execution_folder` 下：

| 目标目录 | 匹配规则 | 删除内容 |
|---------|---------|---------|
| `target*` 子目录 | 下一层 `Log/` 文件夹 | 所有 `.txt` 文件 |
| `*holding*` 子目录 | 目录内 | `api_call*.json` 文件 |

示例目录结构：
```
execution_folder/
├── targetN/
│   └── Log/
│       ├── 20260329.txt    ← 会被删除
│       └── 20260328.txt    ← 会被删除
├── targetR/
│   └── Log/
│       └── ...             ← 会被删除
├── N_holding/
│   ├── api_call_001.json   ← 会被删除
│   ├── api_call_002.json   ← 会被删除
│   └── other_file.dat      ← 保留
└── R_holding/
    └── api_call_xxx.json   ← 会被删除
```

### clean-exec 清理执行目录

在 `execution_folder` 下：
- **保留**：文件名匹配 `target*` 或 `*holding*` 的文件和目录
- **删除**：其余所有文件和目录

## 文件结构

```
D:\量化代码\updateloadconfig\
├── updateloadconfig.py       # 主程序
├── updateloadconfig.json     # 配置文件
└── README.md                 # 本说明文件
```
