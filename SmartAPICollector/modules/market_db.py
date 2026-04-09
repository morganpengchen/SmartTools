# coding=utf-8
"""
行情数据采集入库模块
从掘金 API 拉取历史行情，增量写入 DuckDB

功能：
1. 判断缺失日期 → 拉取 → 入库 → 记 sync_log
2. 60s 数据首次拉 6 个月，后续增量
3. tick 数据首次拉 60 天，后续增量
4. 同步 symbol_master 到 DuckDB

配置项（config.json）：
  "market_db": true,
  "market_db_path": "D:\\QuantData\\market_data.duckdb",
  "market_db_symbols": ["SZSE.300395"],
  "market_db_frequencies": ["tick", "60s"],
  "market_db_tick_lookback_days": 60,
  "market_db_bar_lookback_months": 6
"""
from __future__ import print_function, absolute_import
import traceback
from datetime import datetime, timedelta, date
import json
import threading
import queue
from concurrent.futures import ThreadPoolExecutor, as_completed


def _extract(item, key, default=None):
    """处理 dict / object 两种 API 返回格式"""
    if isinstance(item, dict):
        return item.get(key, default)
    return getattr(item, key, default)


def _to_dict(item, keys):
    """将 API 返回对象转为 dict"""
    return {k: _extract(item, k) for k in keys}


def _get_trading_dates(start_date, end_date):
    """
    获取交易日历

    Args:
        start_date: 开始日期 str 'YYYY-MM-DD'
        end_date: 结束日期 str 'YYYY-MM-DD'
    Returns:
        list[date]: 交易日列表
    """
    from gm.api import get_trading_dates as gm_trading_dates
    dates = gm_trading_dates(exchange='SZSE', start_date=start_date, end_date=end_date)
    if not dates:
        return []
    result = []
    for d in dates:
        if isinstance(d, str):
            result.append(datetime.strptime(d[:10], '%Y-%m-%d').date())
        elif isinstance(d, datetime):
            result.append(d.date())
        elif isinstance(d, date):
            result.append(d)
        else:
            result.append(d)
    return result


def _collect_bars_for_date(symbol, frequency, trade_date, db_mgr):
    """
    采集单日 K 线数据并入库

    Args:
        symbol: 股票代码
        frequency: 频率 '60s'/'300s'/'1800s'/'1d'
        trade_date: date 对象
        db_mgr: DuckDBManager 实例
    Returns:
        int: 写入行数
    """
    from gm.api import history

    date_str = trade_date.strftime('%Y-%m-%d')
    start_time = f'{date_str} 09:00:00'
    end_time = f'{date_str} 16:00:00'

    data = history(
        symbol=symbol,
        frequency=frequency,
        start_time=start_time,
        end_time=end_time,
        df=False
    )

    if not data:
        return 0

    bar_keys = ['bob', 'eob', 'open', 'high', 'low', 'close', 'volume', 'amount', 'pre_close']
    rows = [_to_dict(item, bar_keys) for item in data]
    count = db_mgr.insert_bars(rows, symbol, frequency, trade_date)
    return count


def _collect_ticks_for_date(symbol, trade_date, db_mgr):
    """
    采集单日 Tick 数据并入库

    Args:
        symbol: 股票代码
        trade_date: date 对象
        db_mgr: DuckDBManager 实例
    Returns:
        int: 写入行数
    """
    from gm.api import history

    date_str = trade_date.strftime('%Y-%m-%d')
    start_time = f'{date_str} 09:00:00'
    end_time = f'{date_str} 16:00:00'

    data = history(
        symbol=symbol,
        frequency='tick',
        start_time=start_time,
        end_time=end_time,
        df=False
    )

    if not data:
        return 0

    tick_keys = ['created_at', 'price', 'open', 'high', 'low',
                 'cum_volume', 'cum_amount', 'last_volume', 'last_amount',
                 'trade_type', 'quotes']
    rows = []
    for item in data:
        row = _to_dict(item, tick_keys)
        # quotes 可能是复杂对象，序列化为 JSON 字符串
        if row.get('quotes') and not isinstance(row['quotes'], str):
            try:
                row['quotes'] = json.dumps(row['quotes'], ensure_ascii=False)
            except (TypeError, ValueError):
                row['quotes'] = str(row['quotes'])
        rows.append(row)

    count = db_mgr.insert_ticks(rows, symbol, trade_date)
    return count


def sync_symbol_master(db_mgr, credit_account_id=''):
    """
    从掘金 API 获取全量股票列表，同步到 DuckDB 的 symbol_master 表

    Args:
        db_mgr: DuckDBManager 实例
        credit_account_id: 两融账户 ID（用于查询融资融券属性）
    Returns:
        int: 写入行数
    """
    from gm.api import get_symbol_infos

    print('\n  同步 symbol_master 到 DuckDB ...')

    # 获取全量 A 股
    infos = get_symbol_infos(sec_type1=1010, df=False)
    if not infos:
        print('  [WARN] get_symbol_infos 返回空')
        return 0

    rows = []
    for item in infos:
        sym = _extract(item, 'symbol', '')
        name = _extract(item, 'sec_name', '')
        exchange = sym.split('.')[0] if '.' in sym else ''

        # 判断 board
        board = ''
        code = sym.split('.')[-1] if '.' in sym else ''
        if code.startswith('60'):
            board = '主板'
        elif code.startswith('00'):
            board = '主板'
        elif code.startswith('30'):
            board = '创业板'
        elif code.startswith('68'):
            board = '科创板'

        rows.append({
            'symbol': sym,
            'symbol_name': name,
            'exchange': exchange,
            'board': board,
            'industry': _extract(item, 'industry_name', ''),
            'is_margin': False,
            'is_short_sell': False,
            'pledge_rate': 0,
            'list_date': _extract(item, 'listed_date'),
            'status': 'active',
        })

    # 尝试获取融资融券属性
    if credit_account_id:
        try:
            from gm.api import credit_get_collateral_instruments, credit_get_borrowable_instruments

            collaterals = credit_get_collateral_instruments(
                account_id=credit_account_id, df=False
            )
            collateral_map = {}
            if collaterals:
                for c in collaterals:
                    s = _extract(c, 'symbol', '')
                    collateral_map[s] = _extract(c, 'pledge_rate', 0)

            borrowables = credit_get_borrowable_instruments(
                position_src=1, account_id=credit_account_id, df=False
            )
            borrowable_set = set()
            if borrowables:
                for b in borrowables:
                    borrowable_set.add(_extract(b, 'symbol', ''))

            for row in rows:
                sym = row['symbol']
                if sym in collateral_map:
                    row['is_margin'] = True
                    row['pledge_rate'] = collateral_map[sym]
                if sym in borrowable_set:
                    row['is_short_sell'] = True

        except Exception as e:
            print(f'  [WARN] 融资融券属性获取失败（不影响主数据）: {e}')

    count = db_mgr.insert_symbol_master(rows)
    print(f'  [OK] symbol_master 已同步：{count} 条')
    return count


def collect_to_db(symbols, frequencies, db_path=None,
                  tick_lookback_days=60, bar_lookback_months=6,
                  credit_account_id='',
                  progress_callback=None,
                  workers=1,
                  overwrite=False,
                  bar_start_date=None,
                  bar_end_date=None):
    """
    主入口：采集行情数据到 DuckDB（支持并发）

    Args:
        symbols: 股票代码列表 ['SZSE.300395']
        frequencies: 频率列表 ['tick', '60s']
        db_path: DuckDB 文件路径
        tick_lookback_days: tick 数据回溯天数
        bar_lookback_months: K 线数据回溯月数
        credit_account_id: 两融账户 ID
        progress_callback: 进度回调 fn(done, total, msg)
        workers: 并发线程数（默认 1=串行，建议 3-5）
        overwrite: 是否覆盖已有数据（默认 False=增量）
        bar_start_date: K线起始日 YYYY-MM-DD，设置后忽略 bar_lookback_months（可选）
        bar_end_date: K线结束日 YYYY-MM-DD，默认今天（可选）
    Returns:
        dict: {'total_bars': int, 'total_ticks': int, 'errors': list}
    """
    from utils.db_manager import DuckDBManager

    db_mgr = DuckDBManager(db_path)
    result = {'total_bars': 0, 'total_ticks': 0, 'errors': []}

    try:
        db_mgr.init_tables()

        # 同步 symbol_master
        try:
            sync_symbol_master(db_mgr, credit_account_id)
        except Exception as e:
            msg = f'symbol_master 同步失败：{e}'
            print(f'  [WARN] {msg}')
            result['errors'].append(msg)

        today = date.today()
        # 计算回溯范围（bar_start_date/bar_end_date 优先于 bar_lookback_months）
        if bar_start_date:
            bar_start = date.fromisoformat(bar_start_date)
        else:
            bar_start = today - timedelta(days=bar_lookback_months * 30)
        if bar_end_date:
            bar_end = date.fromisoformat(bar_end_date)
        else:
            bar_end = today
        tick_start = bar_end - timedelta(days=tick_lookback_days)

        bar_start_str = bar_start.strftime('%Y-%m-%d')
        tick_start_str = tick_start.strftime('%Y-%m-%d')
        today_str = bar_end.strftime('%Y-%m-%d')

        # 获取交易日历
        print(f'\n  获取交易日历：{bar_start_str} ~ {today_str}')
        all_trading_dates = _get_trading_dates(bar_start_str, today_str)
        tick_trading_dates = [d for d in all_trading_dates if d >= tick_start]

        print(f'  K 线交易日：{len(all_trading_dates)} 天，Tick 交易日：{len(tick_trading_dates)} 天')

        # 使用并发采集
        if workers > 1:
            return _collect_to_db_concurrent(
                symbols, frequencies, db_mgr,
                all_trading_dates, tick_trading_dates,
                result, progress_callback, workers, overwrite
            )

        # 串行模式（原有逻辑）
        # 计算总任务数（用于进度回调）
        total_tasks = 0
        for symbol in symbols:
            for freq in frequencies:
                if freq == 'tick':
                    total_tasks += len(tick_trading_dates)
                else:
                    total_tasks += len(all_trading_dates)

        done_tasks = 0

        # 逐标的、逐频率采集
        for symbol in symbols:
            for freq in frequencies:
                is_tick = freq == 'tick'
                dates_pool = tick_trading_dates if is_tick else all_trading_dates

                # 查已采集日期
                synced = db_mgr.get_synced_dates(symbol, 'tick' if is_tick else freq)
                missing = [d for d in dates_pool if d not in synced]

                freq_label = 'Tick' if is_tick else freq
                print(f'\n  [{symbol}] {freq_label}: 总{len(dates_pool)}天，已采{len(synced)}天，待采{len(missing)}天')

                if not missing:
                    done_tasks += len(dates_pool)
                    if progress_callback:
                        progress_callback(done_tasks, total_tasks, f'{symbol} {freq_label} 已完成')
                    continue

                for td in missing:
                    try:
                        if is_tick:
                            count = _collect_ticks_for_date(symbol, td, db_mgr)
                            result['total_ticks'] += count
                        else:
                            count = _collect_bars_for_date(symbol, freq, td, db_mgr)
                            result['total_bars'] += count

                        if count > 0:
                            print(f'    {td} → {count} 条')

                    except Exception as e:
                        msg = f'{symbol} {freq_label} {td}: {e}'
                        print(f'    [ERROR] {msg}')
                        result['errors'].append(msg)
                        traceback.print_exc()

                    done_tasks += 1
                    if progress_callback:
                        progress_callback(done_tasks, total_tasks, f'{symbol} {freq_label} {td}')

        print(f'\n  采集汇总：bars={result["total_bars"]}, ticks={result["total_ticks"]}, '
              f'errors={len(result["errors"])}')

    finally:
        db_mgr.close()

    return result


def _collect_to_db_concurrent(symbols, frequencies, db_mgr,
                               all_trading_dates, tick_trading_dates,
                               result, progress_callback, workers, overwrite):
    """
    并发采集实现（ThreadPoolExecutor + Queue + 单写线程）

    Args:
        symbols: 股票代码列表
        frequencies: 频率列表
        db_mgr: DuckDBManager 实例
        all_trading_dates: K 线交易日列表
        tick_trading_dates: Tick 交易日列表
        result: 结果 dict
        progress_callback: 进度回调
        workers: 并发线程数
        overwrite: 是否覆盖已有数据
    Returns:
        dict: result 更新后的结果
    """
    # 写入队列（API 线程 → 写入线程）
    write_queue = queue.Queue()
    # 写入线程停止信号
    stop_event = threading.Event()
    # 进度锁
    progress_lock = threading.Lock()

    # 统计总任务数
    total_tasks = 0
    for symbol in symbols:
        for freq in frequencies:
            if freq == 'tick':
                total_tasks += len(tick_trading_dates)
            else:
                total_tasks += len(all_trading_dates)

    done_tasks = [0]  # 用 list 实现线程间共享计数

    def api_fetch_task(symbol, freq, trade_date, is_tick):
        """API 线程：拉取单日数据，放入写入队列"""
        from gm.api import history

        try:
            date_str = trade_date.strftime('%Y-%m-%d')
            start_time = f'{date_str} 09:00:00'
            end_time = f'{date_str} 16:00:00'

            data = history(
                symbol=symbol,
                frequency='tick' if is_tick else freq,
                start_time=start_time,
                end_time=end_time,
                df=False
            )

            if not data:
                return (symbol, freq, trade_date, None, 0)

            if is_tick:
                tick_keys = ['created_at', 'price', 'open', 'high', 'low',
                             'cum_volume', 'cum_amount', 'last_volume', 'last_amount',
                             'trade_type', 'quotes']
                rows = []
                for item in data:
                    row = _to_dict(item, tick_keys)
                    if row.get('quotes') and not isinstance(row['quotes'], str):
                        try:
                            row['quotes'] = json.dumps(row['quotes'], ensure_ascii=False)
                        except (TypeError, ValueError):
                            row['quotes'] = str(row['quotes'])
                    rows.append(row)
                return (symbol, freq, trade_date, rows, 'tick')
            else:
                bar_keys = ['bob', 'eob', 'open', 'high', 'low', 'close', 'volume', 'amount', 'pre_close']
                rows = [_to_dict(item, bar_keys) for item in data]
                return (symbol, freq, trade_date, rows, freq)

        except Exception as e:
            return (symbol, freq, trade_date, None, 0, str(e))

    def db_writer_thread():
        """写入线程：从队列取数据，串行写入 DuckDB"""
        local_bars = 0
        local_ticks = 0
        local_errors = []

        while not stop_event.is_set() or not write_queue.empty():
            try:
                task = write_queue.get(timeout=0.5)
                if task is None:  # 停止信号
                    break

                symbol, freq, trade_date, rows, data_type = task[:5]
                error_msg = task[5] if len(task) > 5 else None

                if error_msg:
                    local_errors.append(f'{symbol} {freq} {trade_date}: {error_msg}')
                    continue

                if not rows:
                    continue

                try:
                    if data_type == 'tick':
                        count = db_mgr.insert_ticks(rows, symbol, trade_date, overwrite=overwrite)
                        local_ticks += count
                    else:
                        count = db_mgr.insert_bars(rows, symbol, freq, trade_date, overwrite=overwrite)
                        local_bars += count
                except Exception as e:
                    local_errors.append(f'{symbol} {freq} {trade_date} write: {e}')

                with progress_lock:
                    done_tasks[0] += 1
                    if progress_callback:
                        progress_callback(done_tasks[0], total_tasks, f'{symbol} {freq} {trade_date}')

            except queue.Empty:
                continue
            except Exception as e:
                print(f'[DB Writer Error] {e}')

        # 写回全局 result
        result['total_bars'] += local_bars
        result['total_ticks'] += local_ticks
        result['errors'].extend(local_errors)

    # 启动写入线程
    writer_thread = threading.Thread(target=db_writer_thread, daemon=True, name='db-writer')
    writer_thread.start()

    # 提交 API 采集任务到线程池
    tasks_to_submit = []
    for symbol in symbols:
        for freq in frequencies:
            is_tick = freq == 'tick'
            dates_pool = tick_trading_dates if is_tick else all_trading_dates

            # 查已采集日期（仅在非 overwrite 模式下跳过）
            if not overwrite:
                synced = db_mgr.get_synced_dates(symbol, 'tick' if is_tick else freq)
                missing = [d for d in dates_pool if d not in synced]
            else:
                missing = dates_pool  # overwrite 模式全部重新采集

            freq_label = 'Tick' if is_tick else freq
            mode_str = '覆盖模式' if overwrite else '增量模式'
            print(f'\n  [{symbol}] {freq_label} {mode_str}: 总{len(dates_pool)}天，待采{len(missing)}天')

            for td in missing:
                tasks_to_submit.append((symbol, freq, td, is_tick))

    print(f'\n  启动 {workers} 线程并发采集，共 {len(tasks_to_submit)} 个任务...')

    # 线程池执行
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = []
        for symbol, freq, td, is_tick in tasks_to_submit:
            future = executor.submit(api_fetch_task, symbol, freq, td, is_tick)
            futures.append(future)

        # 等待 API 任务完成，将结果放入写入队列
        for future in as_completed(futures):
            fetch_result = future.result()
            write_queue.put(fetch_result)

    # 发送停止信号给写入线程
    write_queue.put(None)
    stop_event.set()

    # 等待写入线程完成
    writer_thread.join(timeout=10)

    print(f'\n  并发采集完成：bars={result["total_bars"]}, ticks={result["total_ticks"]}, '
          f'errors={len(result["errors"])}')

    return result
