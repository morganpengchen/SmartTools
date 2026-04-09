# coding=utf-8
"""
DuckDB 数据库连接管理与建表模块
提供行情数据库的创建、连接、增量写入能力

数据库文件：D:/QuantData/market_data.duckdb
"""
from __future__ import print_function, absolute_import
import os
import duckdb

DEFAULT_DB_PATH = r'D:\QuantData\market_data.duckdb'

# 建表 DDL
_DDL_STATEMENTS = [
    # 1. 多频率 K 线统一表
    """
    CREATE TABLE IF NOT EXISTS bars (
        symbol      VARCHAR NOT NULL,
        frequency   VARCHAR NOT NULL,
        bob         TIMESTAMP NOT NULL,
        eob         TIMESTAMP NOT NULL,
        open        DOUBLE,
        high        DOUBLE,
        low         DOUBLE,
        close       DOUBLE,
        volume      BIGINT,
        amount      DOUBLE,
        pre_close   DOUBLE,
        PRIMARY KEY (symbol, frequency, eob)
    )
    """,
    # 2. Tick 数据
    """
    CREATE TABLE IF NOT EXISTS tick_data (
        symbol       VARCHAR NOT NULL,
        created_at   TIMESTAMP NOT NULL,
        price        DOUBLE,
        open         DOUBLE,
        high         DOUBLE,
        low          DOUBLE,
        cum_volume   BIGINT,
        cum_amount   DOUBLE,
        last_volume  INTEGER,
        last_amount  DOUBLE,
        trade_type   INTEGER,
        quotes       VARCHAR,
        PRIMARY KEY (symbol, created_at)
    )
    """,
    # 3. 股票主数据
    """
    CREATE TABLE IF NOT EXISTS symbol_master (
        symbol          VARCHAR PRIMARY KEY,
        symbol_name     VARCHAR NOT NULL,
        exchange        VARCHAR,
        board           VARCHAR,
        industry        VARCHAR,
        is_margin       BOOLEAN DEFAULT FALSE,
        is_short_sell   BOOLEAN DEFAULT FALSE,
        pledge_rate     DOUBLE DEFAULT 0,
        list_date       DATE,
        status          VARCHAR DEFAULT 'active',
        updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    # 4. 每日账户净值快照
    """
    CREATE TABLE IF NOT EXISTS daily_nav (
        trade_date     DATE NOT NULL,
        account_type   VARCHAR NOT NULL,
        nav            DOUBLE,
        cash_available DOUBLE,
        position_value DOUBLE,
        floating_pnl   DOUBLE,
        liability      DOUBLE,
        net_asset      DOUBLE,
        PRIMARY KEY (trade_date, account_type)
    )
    """,
    # 5. 数据采集日志
    """
    CREATE TABLE IF NOT EXISTS data_sync_log (
        symbol      VARCHAR NOT NULL,
        frequency   VARCHAR NOT NULL,
        trade_date  DATE NOT NULL,
        record_count INTEGER,
        sync_time   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (symbol, frequency, trade_date)
    )
    """,
]


class DuckDBManager:
    """DuckDB 连接管理器"""

    def __init__(self, db_path=None):
        self.db_path = db_path or DEFAULT_DB_PATH
        self._conn = None

    def connect(self, read_only=False):
        """获取连接（懒初始化）"""
        if self._conn is None:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            self._conn = duckdb.connect(self.db_path, read_only=read_only)
        return self._conn

    def close(self):
        """关闭连接"""
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def init_tables(self):
        """创建所有表（如不存在）"""
        conn = self.connect()
        for ddl in _DDL_STATEMENTS:
            conn.execute(ddl)
        print(f'[OK] DuckDB 表结构已初始化：{self.db_path}')

    def get_synced_dates(self, symbol, frequency):
        """查询已采集日期列表"""
        conn = self.connect()
        rows = conn.execute(
            "SELECT trade_date FROM data_sync_log WHERE symbol=? AND frequency=? ORDER BY trade_date",
            [symbol, frequency]
        ).fetchall()
        return {row[0] for row in rows}

    def insert_bars(self, rows, symbol, frequency, trade_date, overwrite=False):
        """
        写入 K 线数据

        Args:
            rows: list[dict]
            symbol: 股票代码
            frequency: 频率
            trade_date: 交易日期
            overwrite: 是否覆盖已有数据
        Returns:
            int: 实际写入行数
        """
        if not rows:
            return 0
        conn = self.connect()
        count = 0

        # 覆盖模式：先删除该日期的数据
        if overwrite:
            conn.execute(
                "DELETE FROM bars WHERE symbol=? AND frequency=? AND DATE(eob)=?",
                [symbol, frequency, trade_date]
            )

        for r in rows:
            try:
                conn.execute(
                    """INSERT OR IGNORE INTO bars
                       (symbol, frequency, bob, eob, open, high, low, close, volume, amount, pre_close)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    [symbol, frequency,
                     r.get('bob'), r.get('eob'),
                     r.get('open'), r.get('high'), r.get('low'), r.get('close'),
                     r.get('volume'), r.get('amount'), r.get('pre_close')]
                )
                count += 1
            except duckdb.ConstraintException:
                pass
        # 记录 sync_log
        conn.execute(
            """INSERT OR REPLACE INTO data_sync_log (symbol, frequency, trade_date, record_count, sync_time)
               VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)""",
            [symbol, frequency, trade_date, count]
        )
        return count

    def insert_ticks(self, rows, symbol, trade_date, overwrite=False):
        """
        写入 Tick 数据

        Args:
            rows: list[dict]
            symbol: 股票代码
            trade_date: 交易日期
            overwrite: 是否覆盖已有数据
        Returns:
            int: 实际写入行数
        """
        if not rows:
            return 0
        conn = self.connect()
        count = 0

        # 覆盖模式：先删除该日期的数据
        if overwrite:
            conn.execute(
                "DELETE FROM tick_data WHERE symbol=? AND DATE(created_at)=?",
                [symbol, trade_date]
            )

        for r in rows:
            try:
                conn.execute(
                    """INSERT OR IGNORE INTO tick_data
                       (symbol, created_at, price, open, high, low,
                        cum_volume, cum_amount, last_volume, last_amount, trade_type, quotes)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    [symbol,
                     r.get('created_at'),
                     r.get('price'), r.get('open'), r.get('high'), r.get('low'),
                     r.get('cum_volume'), r.get('cum_amount'),
                     r.get('last_volume'), r.get('last_amount'),
                     r.get('trade_type'), r.get('quotes')]
                )
                count += 1
            except duckdb.ConstraintException:
                pass
        conn.execute(
            """INSERT OR REPLACE INTO data_sync_log (symbol, frequency, trade_date, record_count, sync_time)
               VALUES (?, 'tick', ?, ?, CURRENT_TIMESTAMP)""",
            [symbol, trade_date, count]
        )
        return count

    def insert_symbol_master(self, rows):
        """
        批量写入/更新股票主数据
        """
        if not rows:
            return 0
        conn = self.connect()
        count = 0
        for r in rows:
            conn.execute(
                """INSERT OR REPLACE INTO symbol_master
                   (symbol, symbol_name, exchange, board, industry,
                    is_margin, is_short_sell, pledge_rate, list_date, status, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
                [r.get('symbol'), r.get('symbol_name', ''),
                 r.get('exchange'), r.get('board'), r.get('industry'),
                 r.get('is_margin', False), r.get('is_short_sell', False),
                 r.get('pledge_rate', 0), r.get('list_date'),
                 r.get('status', 'active')]
            )
            count += 1
        return count

    def query(self, sql, params=None):
        """执行查询，返回结果列表"""
        conn = self.connect()
        if params:
            return conn.execute(sql, params).fetchall()
        return conn.execute(sql).fetchall()

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
