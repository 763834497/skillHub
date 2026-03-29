"""
数据获取模块
============
使用 AKShare 获取 A 股市场人气分析所需的各类数据。
提供统一的数据获取接口，供三大指标分析脚本调用。
"""

import akshare as ak
import pandas as pd
from datetime import datetime, timedelta
import time
import sys


def _retry(func, max_retries=3, delay=2):
    """通用重试装饰器，处理 AKShare 网络请求失败"""
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            if attempt < max_retries - 1:
                print(f"  ⚡ 请求失败，{delay}秒后重试 ({attempt + 1}/{max_retries}): {e}")
                time.sleep(delay)
            else:
                print(f"  ❌ 请求最终失败: {e}")
                raise


def get_index_data(symbol="000001", period="daily", days=20):
    """
    获取大盘指数行情数据

    参数:
        symbol: 指数代码，默认 000001（上证指数）
        period: 周期，默认 daily
        days: 获取最近多少天的数据

    返回:
        DataFrame 包含日期、开盘、收盘、最高、最低、成交量等
    """
    print(f"📊 获取指数 {symbol} 近 {days} 天行情数据...")

    try:
        def _fetch():
            df = ak.stock_zh_index_daily_em(symbol=symbol)
            return df

        df = _retry(_fetch)

        if df is None or len(df) == 0:
            print(f"  ⚠️ 主接口返回空数据，尝试备选接口...")
            def _fetch_alt():
                df = ak.stock_zh_index_spot_em()
                df = df[df["代码"] == symbol]
                return df
            df = _retry(_fetch_alt)

        # 确保日期列格式正确
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"])
        elif "日期" in df.columns:
            df["date"] = pd.to_datetime(df["日期"])

        # 取最近 N 天
        if len(df) > days:
            df = df.tail(days).reset_index(drop=True)
        
        print(f"  ✅ 获取到 {len(df)} 条记录")
        return df
    except Exception as e:
        print(f"  ❌ 获取指数数据失败: {e}")
        return pd.DataFrame()


def get_a_stock_spot():
    """
    获取 A 股全市场实时行情快照

    返回:
        DataFrame 包含代码、名称、最新价、涨跌幅、涨跌额、成交量、成交额、换手率等
    """
    print("📊 获取 A 股全市场实时行情...")

    def _fetch():
        df = ak.stock_zh_a_spot_em()
        return df

    df = _retry(_fetch)
    print(f"  ✅ 获取到 {len(df)} 只股票数据")
    return df


def get_limit_up_pool():
    """
    获取当日涨停股票池

    返回:
        DataFrame 涨停股票列表
    """
    print("📊 获取今日涨停股票池...")
    today = datetime.now().strftime("%Y%m%d")

    def _fetch():
        df = ak.stock_zt_pool_em(date=today)
        return df

    try:
        df = _retry(_fetch)
        print(f"  ✅ 今日涨停 {len(df)} 只")
        return df
    except Exception:
        print("  ⚠️ 今日涨停数据暂不可用（可能非交易时间）")
        return pd.DataFrame()


def get_limit_down_pool():
    """
    获取当日跌停股票池

    返回:
        DataFrame 跌停股票列表
    """
    print("📊 获取今日跌停股票池...")
    today = datetime.now().strftime("%Y%m%d")

    def _fetch():
        df = ak.stock_zt_pool_dtgc_em(date=today)
        return df

    try:
        df = _retry(_fetch)
        print(f"  ✅ 今日跌停 {len(df)} 只")
        return df
    except Exception:
        print("  ⚠️ 今日跌停数据暂不可用（可能非交易时间）")
        return pd.DataFrame()


def get_margin_data(days=20):
    """
    获取融资融券数据

    参数:
        days: 获取最近多少天的数据

    返回:
        DataFrame 包含融资余额、融资买入额等
    """
    print(f"📊 获取融资融券数据（近 {days} 天）...")

    def _fetch():
        # 获取沪深两市融资融券汇总数据
        df = ak.stock_margin_sse(start_date=(datetime.now() - timedelta(days=days * 2)).strftime("%Y%m%d"),
                                  end_date=datetime.now().strftime("%Y%m%d"))
        return df

    try:
        df = _retry(_fetch)
        df = df.tail(days).reset_index(drop=True)
        print(f"  ✅ 获取到 {len(df)} 条融资融券记录")
        return df
    except Exception as e:
        print(f"  ⚠️ 融资融券数据获取失败: {e}")
        # 尝试备选接口
        try:
            def _fetch_alt():
                df = ak.stock_margin_underlying_info_szse()
                return df
            df = _retry(_fetch_alt)
            print(f"  ✅ 使用备选接口获取到融资数据")
            return df
        except Exception as e2:
            print(f"  ❌ 所有融资融券接口均失败: {e2}")
            return pd.DataFrame()


def get_limit_up_history(days=14):
    """
    获取近 N 个交易日的涨停数量历史

    通过遍历历史日期获取每天的涨停数据

    参数:
        days: 获取最近多少个交易日

    返回:
        list[dict] 每个交易日的涨停/跌停数量
    """
    print(f"📊 获取近 {days} 个交易日的涨跌停历史数据...")
    history = []
    current_date = datetime.now()
    attempts = 0
    max_attempts = days * 2  # 考虑周末和节假日

    while len(history) < days and attempts < max_attempts:
        date_str = current_date.strftime("%Y%m%d")
        attempts += 1

        try:
            # 尝试获取涨停数据
            zt_df = ak.stock_zt_pool_em(date=date_str)
            zt_count = len(zt_df) if zt_df is not None else 0
        except Exception:
            zt_count = None  # 非交易日

        if zt_count is not None:
            try:
                dt_df = ak.stock_zt_pool_dtgc_em(date=date_str)
                dt_count = len(dt_df) if dt_df is not None else 0
            except Exception:
                dt_count = 0

            history.append({
                "日期": date_str,
                "涨停数": zt_count,
                "跌停数": dt_count,
            })
            print(f"  📅 {date_str}: 涨停 {zt_count} 只, 跌停 {dt_count} 只")

        current_date -= timedelta(days=1)
        time.sleep(0.5)  # 避免请求过频

    history.reverse()  # 按时间正序排列
    print(f"  ✅ 获取到 {len(history)} 个交易日的涨跌停历史")
    return history


# ===================== 主程序：验证数据获取 =====================

if __name__ == "__main__":
    print("=" * 60)
    print("🔍 市场人气分析 — 数据获取模块验证")
    print("=" * 60)
    print()

    # 1. 测试指数数据
    try:
        idx_df = get_index_data("000001", days=5)
        print(f"  最新收盘: {idx_df.iloc[-1].to_dict()}")
    except Exception as e:
        print(f"  ❌ 指数数据获取失败: {e}")

    print()

    # 2. 测试 A 股实时行情
    try:
        spot_df = get_a_stock_spot()
        # 显示基本统计
        if "涨跌幅" in spot_df.columns:
            up_count = len(spot_df[spot_df["涨跌幅"] > 0])
            down_count = len(spot_df[spot_df["涨跌幅"] < 0])
            flat_count = len(spot_df[spot_df["涨跌幅"] == 0])
            print(f"  上涨: {up_count}, 下跌: {down_count}, 平盘: {flat_count}")
    except Exception as e:
        print(f"  ❌ A 股行情获取失败: {e}")

    print()

    # 3. 测试涨跌停数据
    try:
        zt_df = get_limit_up_pool()
        dt_df = get_limit_down_pool()
    except Exception as e:
        print(f"  ❌ 涨跌停数据获取失败: {e}")

    print()

    # 4. 测试融资融券数据
    try:
        margin_df = get_margin_data(days=5)
        if not margin_df.empty:
            print(f"  融资融券数据列: {list(margin_df.columns)}")
            print(f"  最新记录: {margin_df.iloc[-1].to_dict()}")
    except Exception as e:
        print(f"  ❌ 融资融券数据获取失败: {e}")

    print()
    print("=" * 60)
    print("✅ 数据获取模块验证完成")
    print("=" * 60)
