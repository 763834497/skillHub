"""
策略回测模块
============
验证量价分析策略的历史表现，评估策略有效性。
"""

import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import argparse
import sys
import json


def _retry(func, max_retries=3, delay=2):
    """通用重试装饰器"""
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            if attempt < max_retries - 1:
                print(f"  ⚡ 请求失败，{delay}秒后重试 ({attempt + 1}/{max_retries}): {e}")
                import time
                time.sleep(delay)
            else:
                print(f"  ❌ 请求最终失败: {e}")
                raise


def get_stock_data(symbol, start_date, end_date):
    """
    获取股票历史数据
    
    参数:
        symbol: 股票代码
        start_date: 开始日期 (YYYY-MM-DD)
        end_date: 结束日期 (YYYY-MM-DD)
    
    返回:
        DataFrame
    """
    print(f"📊 获取股票 {symbol} 从 {start_date} 到 {end_date} 的数据...")
    
    def _fetch():
        df = ak.stock_zh_a_hist(symbol=symbol, period="daily", 
                                start_date=start_date.replace("-", ""),
                                end_date=end_date.replace("-", ""),
                                adjust="qfq")
        return df
    
    try:
        df = _retry(_fetch)
        print(f"  ✅ 获取到 {len(df)} 条记录")
        return df
    except Exception as e:
        print(f"  ❌ 获取数据失败: {e}")
        return pd.DataFrame()


def calculate_indicators(df):
    """
    计算技术指标
    """
    df = df.copy()
    
    df['成交量_MA5'] = df['成交量'].rolling(window=5).mean()
    
    delta = df['收盘'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=6).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=6).mean()
    rs = gain / loss
    df['RSI6'] = 100 * rs / (1 + rs)
    
    ema_fast = df['收盘'].ewm(span=12, adjust=False).mean()
    ema_slow = df['收盘'].ewm(span=26, adjust=False).mean()
    df['DIF'] = ema_fast - ema_slow
    df['DEA'] = df['DIF'].ewm(span=9, adjust=False).mean()
    df['MACD'] = (df['DIF'] - df['DEA']) * 2
    
    low_n = df['最低'].rolling(window=9).min()
    high_n = df['最高'].rolling(window=9).max()
    df['RSV'] = (df['收盘'] - low_n) / (high_n - low_n) * 100
    df['K'] = df['RSV'].ewm(alpha=1/3, adjust=False).mean()
    df['D'] = df['K'].ewm(alpha=1/3, adjust=False).mean()
    df['J'] = 3 * df['K'] - 2 * df['D']
    
    return df


def generate_signals(df):
    """
    生成买卖信号
    
    返回:
        DataFrame 添加信号列
    """
    df = df.copy()
    df['买入信号'] = 0
    df['卖出信号'] = 0
    df['信号得分'] = 0
    
    for i in range(30, len(df)):
        buy_score = 0
        sell_score = 0
        
        vol_ratio = df.iloc[i]['成交量'] / df.iloc[i]['成交量_MA5'] if df.iloc[i]['成交量_MA5'] > 0 else 1
        price_change = (df.iloc[i]['收盘'] - df.iloc[i-1]['收盘']) / df.iloc[i-1]['收盘'] * 100
        
        if price_change > 0 and vol_ratio > 1.2:
            buy_score += 15
        elif price_change > 0 and vol_ratio < 0.8:
            sell_score += 10
        
        if df.iloc[i]['RSI6'] < 30:
            buy_score += 15
        elif df.iloc[i]['RSI6'] > 70:
            sell_score += 15
        
        if i >= 2:
            if (df.iloc[i]['DIF'] > df.iloc[i]['DEA'] and 
                df.iloc[i-1]['DIF'] <= df.iloc[i-1]['DEA']):
                buy_score += 15
            elif (df.iloc[i]['DIF'] < df.iloc[i]['DEA'] and 
                  df.iloc[i-1]['DIF'] >= df.iloc[i-1]['DEA']):
                sell_score += 15
        
        if i >= 2:
            if (df.iloc[i]['K'] > df.iloc[i]['D'] and 
                df.iloc[i-1]['K'] <= df.iloc[i-1]['D'] and
                df.iloc[i]['K'] < 30):
                buy_score += 20
            elif (df.iloc[i]['K'] < df.iloc[i]['D'] and 
                  df.iloc[i-1]['K'] >= df.iloc[i-1]['D'] and
                  df.iloc[i]['K'] > 70):
                sell_score += 20
        
        if df.iloc[i]['J'] < 10:
            buy_score += 10
        elif df.iloc[i]['J'] > 90:
            sell_score += 10
        
        df.iloc[i, df.columns.get_loc('信号得分')] = buy_score - sell_score
        
        if buy_score >= 30 and (buy_score - sell_score) > 15:
            df.iloc[i, df.columns.get_loc('买入信号')] = 1
        elif sell_score >= 30 and (sell_score - buy_score) > 15:
            df.iloc[i, df.columns.get_loc('卖出信号')] = 1
    
    return df


def backtest_strategy(df, initial_capital=100000, commission_rate=0.0003):
    """
    回测策略
    
    参数:
        df: 包含信号的DataFrame
        initial_capital: 初始资金
        commission_rate: 手续费率
    
    返回:
        dict 回测结果
    """
    capital = initial_capital
    position = 0
    shares = 0
    trades = []
    
    for i in range(len(df)):
        date = df.iloc[i]['日期'] if '日期' in df.columns else df.index[i]
        price = df.iloc[i]['收盘']
        buy_signal = df.iloc[i]['买入信号']
        sell_signal = df.iloc[i]['卖出信号']
        
        if buy_signal == 1 and position == 0:
            shares = int(capital * 0.95 / price / 100) * 100
            if shares > 0:
                cost = shares * price * (1 + commission_rate)
                capital -= cost
                position = 1
                trades.append({
                    '日期': str(date),
                    '操作': '买入',
                    '价格': round(price, 2),
                    '数量': shares,
                    '金额': round(cost, 2),
                    '剩余资金': round(capital, 2)
                })
        
        elif sell_signal == 1 and position == 1:
            revenue = shares * price * (1 - commission_rate)
            capital += revenue
            position = 0
            trades.append({
                '日期': str(date),
                '操作': '卖出',
                '价格': round(price, 2),
                '数量': shares,
                '金额': round(revenue, 2),
                '剩余资金': round(capital, 2)
            })
            shares = 0
    
    if position == 1:
        last_price = df.iloc[-1]['收盘']
        revenue = shares * last_price * (1 - commission_rate)
        capital += revenue
        position = 0
        trades.append({
            '日期': str(df.iloc[-1]['日期'] if '日期' in df.columns else df.index[-1]),
            '操作': '清仓',
            '价格': round(last_price, 2),
            '数量': shares,
            '金额': round(revenue, 2),
            '剩余资金': round(capital, 2)
        })
    
    final_capital = capital
    total_return = (final_capital - initial_capital) / initial_capital * 100
    
    buy_hold_shares = int(initial_capital * 0.95 / df.iloc[0]['收盘'] / 100) * 100
    buy_hold_value = buy_hold_shares * df.iloc[-1]['收盘']
    buy_hold_return = (buy_hold_value - initial_capital) / initial_capital * 100
    
    win_trades = 0
    total_trades = 0
    for i in range(0, len(trades) - 1, 2):
        if i + 1 < len(trades):
            if trades[i]['操作'] == '买入' and trades[i+1]['操作'] in ['卖出', '清仓']:
                total_trades += 1
                if trades[i+1]['金额'] > trades[i]['金额']:
                    win_trades += 1
    
    win_rate = (win_trades / total_trades * 100) if total_trades > 0 else 0
    
    return {
        '初始资金': initial_capital,
        '最终资金': round(final_capital, 2),
        '总收益率': round(total_return, 2),
        '买入持有收益率': round(buy_hold_return, 2),
        '交易次数': len([t for t in trades if t['操作'] == '买入']),
        '盈利次数': win_trades,
        '总交易次数': total_trades,
        '胜率': round(win_rate, 2),
        '交易记录': trades
    }


def print_backtest_report(result, symbol):
    """
    打印回测报告
    """
    print(f"\n{'='*60}")
    print(f"📊 策略回测报告 - {symbol}")
    print(f"{'='*60}\n")
    
    print(f"【资金情况】")
    print(f"初始资金: {result['初始资金']:,.2f} 元")
    print(f"最终资金: {result['最终资金']:,.2f} 元")
    print(f"总收益: {result['最终资金'] - result['初始资金']:,.2f} 元")
    print(f"总收益率: {result['总收益率']}%\n")
    
    print(f"【对比基准】")
    print(f"买入持有收益率: {result['买入持有收益率']}%")
    if result['总收益率'] > result['买入持有收益率']:
        print(f"✅ 策略跑赢买入持有策略 {result['总收益率'] - result['买入持有收益率']:.2f}%")
    else:
        print(f"⚠️ 策略跑输买入持有策略 {result['买入持有收益率'] - result['总收益率']:.2f}%\n")
    
    print(f"【交易统计】")
    print(f"交易次数: {result['交易次数']} 次")
    print(f"盈利次数: {result['盈利次数']} 次")
    print(f"胜率: {result['胜率']}%\n")
    
    if result['交易记录']:
        print(f"【交易记录】")
        print(f"{'日期':<12} {'操作':<6} {'价格':<8} {'数量':<8} {'金额':<12} {'剩余资金':<12}")
        print("-" * 60)
        for trade in result['交易记录']:
            print(f"{trade['日期']:<12} {trade['操作']:<6} {trade['价格']:<8} "
                  f"{trade['数量']:<8} {trade['金额']:<12,.2f} {trade['剩余资金']:<12,.2f}")
    
    print(f"\n{'='*60}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="策略回测工具")
    parser.add_argument("--stock", "-s", type=str, required=True, help="股票代码")
    parser.add_argument("--start", type=str, help="开始日期 (YYYY-MM-DD)")
    parser.add_argument("--end", type=str, help="结束日期 (YYYY-MM-DD)")
    parser.add_argument("--capital", type=float, default=100000, help="初始资金，默认100000元")
    parser.add_argument("--output", "-o", type=str, help="输出文件路径（JSON格式）")
    
    args = parser.parse_args()
    
    if not args.start:
        args.start = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
    if not args.end:
        args.end = datetime.now().strftime("%Y-%m-%d")
    
    print(f"\n{'='*60}")
    print(f"🔍 开始回测策略")
    print(f"{'='*60}\n")
    print(f"股票代码: {args.stock}")
    print(f"回测区间: {args.start} 至 {args.end}")
    print(f"初始资金: {args.capital:,.2f} 元\n")
    
    df = get_stock_data(args.stock, args.start, args.end)
    
    if df.empty:
        print("❌ 无法获取数据，回测终止")
        sys.exit(1)
    
    print("\n📊 计算技术指标...")
    df = calculate_indicators(df)
    
    print("📊 生成买卖信号...")
    df = generate_signals(df)
    
    print("📊 执行回测...")
    result = backtest_strategy(df, args.capital)
    
    print_backtest_report(result, args.stock)
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"✅ 回测结果已保存到: {args.output}")
