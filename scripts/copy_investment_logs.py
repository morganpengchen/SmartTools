#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
投资日志文件复制工具
将融资账号 (R) 和普通账号 (N) 的日志文件复制到目标路径，按日期组织目录结构
"""

import os
import shutil
import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Tuple


class InvestmentLogCopier:
    """投资日志文件复制器"""
    
    def __init__(self, 
                 r_source_path: str,
                 n_source_path: str,
                 target_base_path: str,
                 value_date: Optional[str] = None):
        """
        初始化复制器
        
        Args:
            r_source_path: 融资账号源路径
            n_source_path: 普通账号源路径
            target_base_path: 目标基础路径
            value_date: 分析日期 (YYYYMMDD 格式)，默认为今天
        """
        self.r_source = Path(r_source_path)
        self.n_source = Path(n_source_path)
        self.target_base = Path(target_base_path)
        
        # 设置分析日期
        if value_date:
            self.value_date = value_date
        else:
            self.value_date = datetime.now().strftime("%Y%m%d")
        
        print(f"[初始化] 分析日期：{self.value_date}")
        print(f"[初始化] 融资账号源路径：{self.r_source}")
        print(f"[初始化] 普通账号源路径：{self.n_source}")
        print(f"[初始化] 目标基础路径：{self.target_base}")
    
    def find_actual_date(self, source_path: Path) -> Optional[str]:
        """
        查找实际有日志的日期
        
        优先使用 value_date，如果没有则查找最近一天的日志
        
        Args:
            source_path: 源路径
            
        Returns:
            实际日期 (YYYYMMDD 格式) 或 None
        """
        logs_dir = source_path / "logs"
        if not logs_dir.exists():
            return None
        
        # 先尝试 value_date
        pattern = f"strategy_log_{self.value_date}_*.txt"
        files = list(logs_dir.glob(pattern))
        if files:
            print(f"[日期检查] {source_path.name}: 找到 {self.value_date} 的日志")
            return self.value_date
        
        # 查找最近的日志
        all_logs = list(logs_dir.glob("strategy_log_*.txt"))
        if not all_logs:
            return None
        
        # 从文件名提取日期并排序
        date_pattern = re.compile(r'strategy_log_(\d{8})_')
        dates = set()
        for log_file in all_logs:
            match = date_pattern.search(log_file.name)
            if match:
                dates.add(match.group(1))
        
        if dates:
            # 按日期排序，取最近的
            sorted_dates = sorted(dates, reverse=True)
            actual_date = sorted_dates[0]
            print(f"[日期检查] {source_path.name}: {self.value_date} 无日志，使用最近的 {actual_date}")
            return actual_date
        
        return None
    
    def get_target_path(self, actual_date: str) -> Path:
        """
        构建目标路径
        
        结构：target_base/YYYYMM/DD/
        
        Args:
            actual_date: 实际日期 (YYYYMMDD)
            
        Returns:
            目标路径
        """
        year_month = actual_date[:6]  # YYYYMM
        day = actual_date  # YYYYMMDD
        return self.target_base / year_month / day
    
    def create_target_directories(self, target_path: Path) -> Tuple[Path, Path]:
        """
        创建目标目录结构
        
        Args:
            target_path: 基础目标路径
            
        Returns:
            (R 目录路径，N 目录路径)
        """
        r_target = target_path / "R"
        n_target = target_path / "N"
        
        # 创建目录 (如果已存在则不报错)
        r_target.mkdir(parents=True, exist_ok=True)
        n_target.mkdir(parents=True, exist_ok=True)
        
        print(f"[目录创建] R 目录：{r_target}")
        print(f"[目录创建] N 目录：{n_target}")
        
        return r_target, n_target
    
    def clean_directory(self, dir_path: Path):
        """
        清理目录中的所有文件
        
        Args:
            dir_path: 要清理的目录
        """
        if not dir_path.exists():
            return
        
        for item in dir_path.iterdir():
            if item.is_file():
                item.unlink()
                print(f"[清理] 删除文件：{item.name}")
            elif item.is_dir():
                shutil.rmtree(item)
                print(f"[清理] 删除目录：{item.name}")
    
    def copy_files(self, source_path: Path, target_path: Path, actual_date: str):
        """
        复制文件到目标目录
        
        复制内容：
        - context_setting.json
        - logs/strategy_log_{date}_*.txt
        
        Args:
            source_path: 源路径
            target_path: 目标路径
            actual_date: 实际日期
        """
        if not source_path.exists():
            print(f"[警告] 源路径不存在：{source_path}")
            return
        
        # 复制 context_setting.json
        config_file = source_path / "context_setting.json"
        if config_file.exists():
            target_config = target_path / "context_setting.json"
            shutil.copy2(config_file, target_config)
            print(f"[复制] context_setting.json -> {target_path}")
        else:
            print(f"[警告] 配置文件不存在：{config_file}")
        
        # 复制日志文件
        logs_dir = source_path / "logs"
        if logs_dir.exists():
            target_logs = target_path / "logs"
            target_logs.mkdir(exist_ok=True)
            
            # 查找对应日期的日志
            pattern = f"strategy_log_{actual_date}_*.txt"
            log_files = list(logs_dir.glob(pattern))
            
            if not log_files:
                print(f"[警告] 未找到 {actual_date} 的日志文件")
                return
            
            for log_file in log_files:
                target_log = target_logs / log_file.name
                shutil.copy2(log_file, target_log)
                print(f"[复制] {log_file.name} -> {target_logs}")
        else:
            print(f"[警告] 日志目录不存在：{logs_dir}")
    
    def run(self):
        """
        执行复制流程
        """
        print(f"\n{'='*60}")
        print(f"投资日志文件复制工具")
        print(f"{'='*60}\n")
        
        # 1. 查找实际日期
        r_actual_date = self.find_actual_date(self.r_source)
        n_actual_date = self.find_actual_date(self.n_source)
        
        if not r_actual_date and not n_actual_date:
            print("[错误] 未找到任何日志文件")
            return
        
        # 使用相同的日期 (优先 R，其次 N)
        actual_date = r_actual_date or n_actual_date
        print(f"\n[确定日期] 使用日期：{actual_date}")
        
        # 2. 构建目标路径
        target_path = self.get_target_path(actual_date)
        print(f"[目标路径] {target_path}")
        
        # 3. 创建目录结构
        r_target, n_target = self.create_target_directories(target_path)
        
        # 4. 清理现有文件
        print(f"\n[清理] 清理目标目录...")
        self.clean_directory(r_target)
        self.clean_directory(n_target)
        
        # 5. 复制文件
        print(f"\n[复制] 开始复制文件...")
        
        if r_actual_date:
            print(f"\n[融资账号 R]")
            self.copy_files(self.r_source, r_target, r_actual_date)
        
        if n_actual_date:
            print(f"\n[普通账号 N]")
            self.copy_files(self.n_source, n_target, n_actual_date)
        
        print(f"\n{'='*60}")
        print(f"复制完成!")
        print(f"{'='*60}")
        print(f"\n目标路径：{target_path}")
        print(f"R 目录：{r_target}")
        print(f"N 目录：{n_target}")


def load_config(value_date: Optional[str] = None) -> dict:
    """
    加载配置文件
    
    Args:
        value_date: 日期，用于替换配置中的 {DATE} 占位符
        
    Returns:
        配置字典
    """
    # 获取脚本所在目录
    script_dir = Path(__file__).parent
    config_file = script_dir / "copy_config.json"
    
    if config_file.exists():
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # 替换 {DATE} 占位符
        if value_date:
            for key in ['r_source_path', 'n_source_path']:
                if key in config and '{DATE}' in config[key]:
                    config[key] = config[key].replace('{DATE}', value_date)
        
        print(f"[配置] 已加载配置文件：{config_file}")
        return config
    else:
        print(f"[警告] 配置文件不存在：{config_file}")
        return {}


def find_latest_available_date(base_path: str) -> Optional[str]:
    r"""
    查找最近有日志的日期
    
    Args:
        base_path: 基础路径 (如 D:\\Online)
        
    Returns:
        最近的日期 (YYYYMMDD) 或 None
    """
    base = Path(base_path)
    if not base.exists():
        return None
    
    # 获取所有日期目录
    date_dirs = [d for d in base.iterdir() if d.is_dir() and re.match(r'\d{8}', d.name)]
    
    if not date_dirs:
        return None
    
    # 按日期排序，取最近的
    sorted_dirs = sorted(date_dirs, key=lambda x: x.name, reverse=True)
    
    # 检查每个日期是否有日志
    for date_dir in sorted_dirs:
        r_logs = date_dir / "R" / "logs"
        n_logs = date_dir / "N" / "logs"
        
        if r_logs.exists() and list(r_logs.glob("strategy_log_*.txt")):
            return date_dir.name
        if n_logs.exists() and list(n_logs.glob("strategy_log_*.txt")):
            return date_dir.name
    
    return None


def main():
    """主函数"""
    import argparse
    
    # 加载配置文件 (不替换日期，保留 {DATE})
    config = load_config()  # 不传日期，保留占位符
    
    # 检查必需参数
    r_source = config.get("r_source_path", "")
    n_source = config.get("n_source_path", "")
    target = config.get("target_base_path", "")
    
    if not r_source or not n_source or not target:
        print("[错误] 缺少必需参数，请确保 copy_config.json 配置文件存在并包含以下字段:")
        print("  - r_source_path: 融资账号源路径")
        print("  - n_source_path: 普通账号源路径")
        print("  - target_base_path: 目标基础路径")
        return
    
    # 解析命令行参数 (可选覆盖)
    parser = argparse.ArgumentParser(
        description="投资日志文件复制工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 使用配置文件默认值 (自动查找最近日期)
  python copy_investment_logs.py
  
  # 指定日期
  python copy_investment_logs.py -d 20260312
  
  # 覆盖目标路径
  python copy_investment_logs.py -t "D:\\CustomTarget"
        """
    )
    
    parser.add_argument("-r", "--r-source", default=r_source, help="融资账号源路径 (R)")
    parser.add_argument("-n", "--n-source", default=n_source, help="普通账号源路径 (N)")
    parser.add_argument("-t", "--target", default=target, help="目标基础路径")
    parser.add_argument("-d", "--date", default=None, help="分析日期 (YYYYMMDD)，默认自动查找最近")
    
    args = parser.parse_args()
    
    # 确定日期：命令行 > 自动查找 > 今天
    if args.date:
        value_date = args.date
        print(f"[日期] 使用指定日期：{value_date}")
    else:
        # 从路径提取基础路径 (D:\Online)
        r_path = Path(args.r_source)
        if r_path.drive and len(r_path.parts) > 1:
            base_path = str(r_path.parent.parent)  # D:\Online
            latest_date = find_latest_available_date(base_path)
            if latest_date:
                print(f"[日期] 自动找到最近的日志日期：{latest_date}")
                value_date = latest_date
            else:
                value_date = today
                print(f"[日期] 未找到日志，使用今天：{value_date}")
        else:
            value_date = today
            print(f"[日期] 使用今天：{value_date}")
    
    # 用实际日期替换路径中的占位符
    r_source_final = args.r_source.replace('{DATE}', value_date)
    n_source_final = args.n_source.replace('{DATE}', value_date)
    
    # 创建复制器并运行
    copier = InvestmentLogCopier(
        r_source_path=r_source_final,
        n_source_path=n_source_final,
        target_base_path=args.target,
        value_date=value_date
    )
    copier.run()


if __name__ == "__main__":
    main()
