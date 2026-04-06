"""
个股量价分析模块
================
综合运用量价关系分析和动量指标（RSI、MACD、KDJ），
识别个股的潜在买入和卖出信号。
"""

import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import argparse
import sys


def _retry(func, max_retries=3, delay=2):
    """通用重试装饰器，处理 AKShare 网络请求失败"""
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


def get_stock_data(symbol, days=60):
    """
    获取个股历史行情数据
    
    参数:
        symbol: 股票代码（如 000001）
        days: 获取最近多少天的数据
    
    返回:
        DataFrame 包含日期、开盘、收盘、最高、最低、成交量、成交额等
    """
    print(f"📊 获取股票 {symbol} 近 {days} 天行情数据...")
    
    def _fetch():
        df = ak.stock_zh_a_hist(symbol=symbol, period="daily", adjust="qfq")
        return df
    
    try:
        df = _retry(_fetch)
        
        if df is None or len(df) == 0:
            print(f"  ❌ 未获取到数据")
            return pd.DataFrame()
        
        df = df.tail(days).reset_index(drop=True)
        print(f"  ✅ 获取到 {len(df)} 条记录")
        return df
    except Exception as e:
        print(f"  ❌ 获取股票数据失败: {e}")
        return pd.DataFrame()


def calculate_rsi(df, periods=[6, 12, 24]):
    """
    计算RSI指标
    
    参数:
        df: 包含收盘价的DataFrame
        periods: RSI周期列表
    
    返回:
        DataFrame 添加RSI指标列
    """
    for period in periods:
        delta = df['收盘'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        df[f'RSI{period}'] = 100 * rs / (1 + rs)
    
    return df


def calculate_macd(df, fast=12, slow=26, signal=9):
    """
    计算MACD指标
    
    参数:
        df: 包含收盘价的DataFrame
        fast: 快线周期
        slow: 慢线周期
        signal: 信号线周期
    
    返回:
        DataFrame 添加MACD指标列
    """
    ema_fast = df['收盘'].ewm(span=fast, adjust=False).mean()
    ema_slow = df['收盘'].ewm(span=slow, adjust=False).mean()
    
    df['DIF'] = ema_fast - ema_slow
    df['DEA'] = df['DIF'].ewm(span=signal, adjust=False).mean()
    df['MACD'] = (df['DIF'] - df['DEA']) * 2
    
    return df


def calculate_kdj(df, n=9, m1=3, m2=3):
    """
    计算KDJ指标
    
    参数:
        df: 包含最高价、最低价、收盘价的DataFrame
        n: RSV周期
        m1: K值平滑周期
        m2: D值平滑周期
    
    返回:
        DataFrame 添加KDJ指标列
    """
    low_n = df['最低'].rolling(window=n).min()
    high_n = df['最高'].rolling(window=n).max()
    
    df['RSV'] = (df['收盘'] - low_n) / (high_n - low_n) * 100
    df['K'] = df['RSV'].ewm(alpha=1/m1, adjust=False).mean()
    df['D'] = df['K'].ewm(alpha=1/m2, adjust=False).mean()
    df['J'] = 3 * df['K'] - 2 * df['D']
    
    return df


def analyze_volume_price(df):
    """
    分析量价关系
    
    返回:
        dict 量价分析结果
    """
    if len(df) < 5:
        return {}
    
    result = {}
    
    df['成交量_MA5'] = df['成交量'].rolling(window=5).mean()
    df['成交量_MA10'] = df['成交量'].rolling(window=10).mean()
    
    latest = df.iloc[-1]
    prev = df.iloc[-2]
    
    vol_ratio = latest['成交量'] / latest['成交量_MA5'] if latest['成交量_MA5'] > 0 else 1
    
    if vol_ratio > 1.2:
        vol_status = "放量"
    elif vol_ratio < 0.8:
        vol_status = "缩量"
    else:
        vol_status = "平量"
    
    price_change = (latest['收盘'] - prev['收盘']) / prev['收盘'] * 100
    
    if price_change > 0:
        price_trend = "上涨"
    elif price_change < 0:
        price_trend = "下跌"
    else:
        price_trend = "平盘"
    
    if price_trend == "上涨" and vol_status == "放量":
        vp_pattern = "量价齐升"
        vp_signal = "看多"
        vp_score = 80
    elif price_trend == "上涨" and vol_status == "缩量":
        vp_pattern = "量价背离"
        vp_signal = "谨慎"
        vp_score = 40
    elif price_trend == "下跌" and vol_status == "放量":
        vp_pattern = "放量下跌"
        vp_signal = "看空"
        vp_score = 20
    elif price_trend == "下跌" and vol_status == "缩量":
        vp_pattern = "缩量下跌"
        vp_signal = "观望"
        vp_score = 50
    else:
        vp_pattern = "平量整理"
        vp_signal = "中性"
        vp_score = 50
    
    result['成交量比率'] = round(vol_ratio, 2)
    result['成交量状态'] = vol_status
    result['价格趋势'] = price_trend
    result['量价形态'] = vp_pattern
    result['量价信号'] = vp_signal
    result['量价得分'] = vp_score
    
    return result


def detect_rsi_divergence(df):
    """
    检测RSI背离
    
    返回:
        dict RSI背离分析结果
    """
    if len(df) < 20:
        return {}
    
    result = {}
    
    window = min(20, len(df))
    recent_df = df.tail(window).copy()
    
    price_highs = []
    price_lows = []
    rsi_highs = []
    rsi_lows = []
    
    for i in range(2, len(recent_df)):
        if (recent_df.iloc[i]['收盘'] > recent_df.iloc[i-1]['收盘'] and 
            recent_df.iloc[i]['收盘'] > recent_df.iloc[i-2]['收盘']):
            price_highs.append((i, recent_df.iloc[i]['收盘'], recent_df.iloc[i]['RSI6']))
        if (recent_df.iloc[i]['收盘'] < recent_df.iloc[i-1]['收盘'] and 
            recent_df.iloc[i]['收盘'] < recent_df.iloc[i-2]['收盘']):
            price_lows.append((i, recent_df.iloc[i]['收盘'], recent_df.iloc[i]['RSI6']))
    
    if len(price_highs) >= 2:
        if price_highs[-1][1] > price_highs[-2][1] and price_highs[-1][2] < price_highs[-2][2]:
            result['RSI顶背离'] = True
            result['RSI顶背离强度'] = abs(price_highs[-1][2] - price_highs[-2][2])
        else:
            result['RSI顶背离'] = False
    
    if len(price_lows) >= 2:
        if price_lows[-1][1] < price_lows[-2][1] and price_lows[-1][2] > price_lows[-2][2]:
            result['RSI底背离'] = True
            result['RSI底背离强度'] = abs(price_lows[-1][2] - price_lows[-2][2])
        else:
            result['RSI底背离'] = False
    
    return result


def detect_macd_divergence(df):
    """
    检测MACD背离
    
    返回:
        dict MACD背离分析结果
    """
    if len(df) < 20:
        return {}
    
    result = {}
    
    window = min(20, len(df))
    recent_df = df.tail(window).copy()
    
    macd_highs = []
    macd_lows = []
    price_highs = []
    price_lows = []
    
    for i in range(2, len(recent_df)):
        if (recent_df.iloc[i]['MACD'] > recent_df.iloc[i-1]['MACD'] and 
            recent_df.iloc[i]['MACD'] > recent_df.iloc[i-2]['MACD']):
            macd_highs.append((i, recent_df.iloc[i]['MACD'], recent_df.iloc[i]['收盘']))
        if (recent_df.iloc[i]['MACD'] < recent_df.iloc[i-1]['MACD'] and 
            recent_df.iloc[i]['MACD'] < recent_df.iloc[i-2]['MACD']):
            macd_lows.append((i, recent_df.iloc[i]['MACD'], recent_df.iloc[i]['收盘']))
    
    if len(macd_highs) >= 2:
        if macd_highs[-1][2] > macd_highs[-2][2] and macd_highs[-1][1] < macd_highs[-2][1]:
            result['MACD顶背离'] = True
        else:
            result['MACD顶背离'] = False
    
    if len(macd_lows) >= 2:
        if macd_lows[-1][2] < macd_lows[-2][2] and macd_lows[-1][1] > macd_lows[-2][1]:
            result['MACD底背离'] = True
        else:
            result['MACD底背离'] = False
    
    return result


def analyze_technical_indicators(df):
    """
    综合分析技术指标
    
    返回:
        dict 技术指标分析结果
    """
    if len(df) < 30:
        return {}
    
    result = {}
    
    latest = df.iloc[-1]
    prev = df.iloc[-2]
    
    result['RSI6'] = round(latest['RSI6'], 2)
    result['RSI12'] = round(latest['RSI12'], 2)
    result['RSI24'] = round(latest['RSI24'], 2)
    
    if latest['RSI6'] > 80:
        result['RSI状态'] = "超买"
    elif latest['RSI6'] < 20:
        result['RSI状态'] = "超卖"
    elif latest['RSI6'] > 50:
        result['RSI状态'] = "强势"
    else:
        result['RSI状态'] = "弱势"
    
    rsi_div = detect_rsi_divergence(df)
    result.update(rsi_div)
    
    result['DIF'] = round(latest['DIF'], 4)
    result['DEA'] = round(latest['DEA'], 4)
    result['MACD柱'] = round(latest['MACD'], 4)
    
    if latest['DIF'] > prev['DIF'] and latest['DEA'] > prev['DEA']:
        if latest['DIF'] > latest['DEA'] and prev['DIF'] <= prev['DEA']:
            result['MACD交叉'] = "金叉"
        else:
            result['MACD交叉'] = "多头排列"
    elif latest['DIF'] < prev['DIF'] and latest['DEA'] < prev['DEA']:
        if latest['DIF'] < latest['DEA'] and prev['DIF'] >= prev['DEA']:
            result['MACD交叉'] = "死叉"
        else:
            result['MACD交叉'] = "空头排列"
    else:
        result['MACD交叉'] = "震荡"
    
    if latest['DIF'] > 0 and latest['DEA'] > 0:
        result['MACD位置'] = "零轴上方"
    elif latest['DIF'] < 0 and latest['DEA'] < 0:
        result['MACD位置'] = "零轴下方"
    else:
        result['MACD位置'] = "零轴附近"
    
    macd_div = detect_macd_divergence(df)
    result.update(macd_div)
    
    result['K'] = round(latest['K'], 2)
    result['D'] = round(latest['D'], 2)
    result['J'] = round(latest['J'], 2)
    
    if latest['K'] > 80 and latest['D'] > 80:
        result['KDJ状态'] = "超买"
    elif latest['K'] < 20 and latest['D'] < 20:
        result['KDJ状态'] = "超卖"
    else:
        result['KDJ状态'] = "正常"
    
    if latest['K'] > latest['D'] and prev['K'] <= prev['D']:
        if latest['K'] < 20:
            result['KDJ交叉'] = "低位金叉"
        else:
            result['KDJ交叉'] = "金叉"
    elif latest['K'] < latest['D'] and prev['K'] >= prev['D']:
        if latest['K'] > 80:
            result['KDJ交叉'] = "高位死叉"
        else:
            result['KDJ交叉'] = "死叉"
    else:
        result['KDJ交叉'] = "无交叉"
    
    if latest['J'] > 100:
        result['J值状态'] = "极度超买"
    elif latest['J'] < 0:
        result['J值状态'] = "极度超卖"
    else:
        result['J值状态'] = "正常"
    
    return result


def calculate_buy_signals(df, vp_result, tech_result):
    """
    计算买入信号
    
    返回:
        dict 买入信号分析结果
    """
    signals = []
    score = 0
    
    if vp_result.get('量价形态') == "量价齐升":
        signals.append("✅ 量价配合：价格上涨且放量")
        score += 15
    
    if vp_result.get('成交量状态') == "缩量" and vp_result.get('价格趋势') == "下跌":
        signals.append("✅ 缩量下跌：下跌动能减弱")
        score += 10
    
    if tech_result.get('RSI底背离'):
        signals.append(f"✅ RSI底背离：价格新低但RSI未新低")
        score += 20
    
    if tech_result.get('RSI状态') == "超卖":
        signals.append(f"✅ RSI超卖：RSI6={tech_result['RSI6']:.2f}")
        score += 15
    
    if tech_result.get('MACD底背离'):
        signals.append("✅ MACD底背离：价格新低但MACD未新低")
        score += 20
    
    if tech_result.get('MACD交叉') == "金叉":
        signals.append("✅ MACD金叉：DIF上穿DEA")
        score += 15
    
    if tech_result.get('KDJ交叉') == "低位金叉":
        signals.append(f"✅ KDJ低位金叉：K={tech_result['K']:.2f}")
        score += 20
    elif tech_result.get('KDJ交叉') == "金叉":
        signals.append(f"✅ KDJ金叉：K={tech_result['K']:.2f}")
        score += 10
    
    if tech_result.get('KDJ状态') == "超卖":
        signals.append(f"✅ KDJ超卖：K={tech_result['K']:.2f}, D={tech_result['D']:.2f}")
        score += 10
    
    if tech_result.get('J值状态') == "极度超卖":
        signals.append(f"✅ J值极度超卖：J={tech_result['J']:.2f}")
        score += 15
    
    return {
        '买入信号列表': signals,
        '买入信号得分': min(score, 100),
        '买入信号数量': len(signals)
    }


def calculate_sell_signals(df, vp_result, tech_result):
    """
    计算卖出信号
    
    返回:
        dict 卖出信号分析结果
    """
    signals = []
    score = 0
    
    if vp_result.get('量价形态') == "量价背离":
        signals.append("❌ 量价背离：价格上涨但缩量")
        score += 15
    
    if vp_result.get('量价形态') == "放量下跌":
        signals.append("❌ 放量下跌：恐慌性抛售")
        score += 20
    
    if tech_result.get('RSI顶背离'):
        signals.append("❌ RSI顶背离：价格新高但RSI未新高")
        score += 20
    
    if tech_result.get('RSI状态') == "超买":
        signals.append(f"❌ RSI超买：RSI6={tech_result['RSI6']:.2f}")
        score += 15
    
    if tech_result.get('MACD顶背离'):
        signals.append("❌ MACD顶背离：价格新高但MACD未新高")
        score += 20
    
    if tech_result.get('MACD交叉') == "死叉":
        signals.append("❌ MACD死叉：DIF下穿DEA")
        score += 15
    
    if tech_result.get('KDJ交叉') == "高位死叉":
        signals.append(f"❌ KDJ高位死叉：K={tech_result['K']:.2f}")
        score += 20
    elif tech_result.get('KDJ交叉') == "死叉":
        signals.append(f"❌ KDJ死叉：K={tech_result['K']:.2f}")
        score += 10
    
    if tech_result.get('KDJ状态') == "超买":
        signals.append(f"❌ KDJ超买：K={tech_result['K']:.2f}, D={tech_result['D']:.2f}")
        score += 10
    
    if tech_result.get('J值状态') == "极度超买":
        signals.append(f"❌ J值极度超买：J={tech_result['J']:.2f}")
        score += 15
    
    return {
        '卖出信号列表': signals,
        '卖出信号得分': min(score, 100),
        '卖出信号数量': len(signals)
    }


def generate_recommendation(buy_result, sell_result, vp_result, tech_result):
    """
    生成操作建议
    
    返回:
        dict 操作建议
    """
    buy_score = buy_result['买入信号得分']
    sell_score = sell_result['卖出信号得分']
    buy_count = buy_result['买入信号数量']
    sell_count = sell_result['卖出信号数量']
    
    net_score = buy_score - sell_score
    
    if buy_count >= 4 and net_score >= 25:
        signal_type = "强烈买入"
        signal_strength = "★★★★★"
        position = "70-80%"
        action = "立即买入"
    elif buy_count >= 2 and net_score >= 10:
        signal_type = "买入"
        signal_strength = "★★★★☆"
        position = "50-60%"
        action = "逢低买入"
    elif sell_count >= 4 and net_score <= -25:
        signal_type = "强烈卖出"
        signal_strength = "★★★★★"
        position = "建议清仓"
        action = "立即卖出"
    elif sell_count >= 2 and net_score <= -10:
        signal_type = "卖出"
        signal_strength = "★★★★☆"
        position = "建议减仓"
        action = "逢高减仓"
    elif buy_count >= 1 and sell_count >= 1 and abs(net_score) <= 15:
        signal_type = "持仓观望"
        signal_strength = "★★★☆☆"
        position = "维持当前仓位"
        action = "持有"
    elif buy_count >= 1 and net_score > 0:
        signal_type = "持仓"
        signal_strength = "★★★☆☆"
        position = "维持当前仓位"
        action = "持有"
    elif sell_count >= 1 and net_score < 0:
        signal_type = "减仓"
        signal_strength = "★★★☆☆"
        position = "减至半仓"
        action = "部分减仓"
    else:
        signal_type = "观望"
        signal_strength = "★★☆☆☆"
        position = "空仓"
        action = "暂不操作"
    
    return {
        '信号类型': signal_type,
        '信号强度': signal_strength,
        '建议仓位': position,
        '操作行动': action,
        '买入得分': buy_score,
        '卖出得分': sell_score,
        '净得分': net_score
    }


def analyze_stock(symbol, days=60):
    """
    分析单只股票
    
    参数:
        symbol: 股票代码
        days: 分析天数
    
    返回:
        dict 完整分析结果
    """
    print(f"\n{'='*60}")
    print(f"🔍 开始分析股票 {symbol}")
    print(f"{'='*60}\n")
    
    df = get_stock_data(symbol, days)
    
    if df.empty:
        return None
    
    df = calculate_rsi(df)
    df = calculate_macd(df)
    df = calculate_kdj(df)
    
    vp_result = analyze_volume_price(df)
    tech_result = analyze_technical_indicators(df)
    
    buy_result = calculate_buy_signals(df, vp_result, tech_result)
    sell_result = calculate_sell_signals(df, vp_result, tech_result)
    recommendation = generate_recommendation(buy_result, sell_result, vp_result, tech_result)
    
    latest = df.iloc[-1]
    
    result = {
        '股票代码': symbol,
        '分析日期': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        '最新价': round(latest['收盘'], 2),
        '涨跌幅': round((latest['收盘'] - df.iloc[-2]['收盘']) / df.iloc[-2]['收盘'] * 100, 2),
        '量价分析': vp_result,
        '技术指标': tech_result,
        '买入信号': buy_result,
        '卖出信号': sell_result,
        '操作建议': recommendation
    }
    
    return result


def print_analysis_report(result):
    """
    打印分析报告
    """
    if not result:
        print("❌ 分析失败，无数据")
        return
    
    print(f"\n{'='*60}")
    print(f"📊 个股量价分析报告")
    print(f"{'='*60}\n")
    
    print(f"股票代码: {result['股票代码']}")
    print(f"分析日期: {result['分析日期']}")
    print(f"最新价格: {result['最新价']} 元")
    print(f"涨跌幅: {result['涨跌幅']}%\n")
    
    print(f"【综合评分】")
    print(f"买入信号得分: {result['操作建议']['买入得分']}/100")
    print(f"卖出信号得分: {result['操作建议']['卖出得分']}/100")
    print(f"净得分: {result['操作建议']['净得分']}\n")
    
    print(f"【买卖信号】")
    print(f"信号类型: {result['操作建议']['信号类型']}")
    print(f"信号强度: {result['操作建议']['信号强度']}")
    print(f"操作行动: {result['操作建议']['操作行动']}\n")
    
    print(f"【量价分析】")
    vp = result['量价分析']
    print(f"成交量状态: {vp.get('成交量状态', 'N/A')} ({vp.get('成交量比率', 'N/A')}倍均量)")
    print(f"价格趋势: {vp.get('价格趋势', 'N/A')}")
    print(f"量价形态: {vp.get('量价形态', 'N/A')}")
    print(f"量价信号: {vp.get('量价信号', 'N/A')}\n")
    
    print(f"【技术指标】")
    tech = result['技术指标']
    print(f"RSI指标: RSI6={tech.get('RSI6', 'N/A')}, RSI12={tech.get('RSI12', 'N/A')}, RSI24={tech.get('RSI24', 'N/A')}")
    print(f"RSI状态: {tech.get('RSI状态', 'N/A')}")
    if tech.get('RSI底背离'):
        print(f"  ⚠️ RSI底背离")
    if tech.get('RSI顶背离'):
        print(f"  ⚠️ RSI顶背离")
    
    print(f"\nMACD指标: DIF={tech.get('DIF', 'N/A')}, DEA={tech.get('DEA', 'N/A')}, MACD柱={tech.get('MACD柱', 'N/A')}")
    print(f"MACD状态: {tech.get('MACD交叉', 'N/A')}, {tech.get('MACD位置', 'N/A')}")
    if tech.get('MACD底背离'):
        print(f"  ⚠️ MACD底背离")
    if tech.get('MACD顶背离'):
        print(f"  ⚠️ MACD顶背离")
    
    print(f"\nKDJ指标: K={tech.get('K', 'N/A')}, D={tech.get('D', 'N/A')}, J={tech.get('J', 'N/A')}")
    print(f"KDJ状态: {tech.get('KDJ状态', 'N/A')}, {tech.get('KDJ交叉', 'N/A')}")
    print(f"J值状态: {tech.get('J值状态', 'N/A')}\n")
    
    print(f"【买入信号】({result['买入信号']['买入信号数量']}条)")
    for signal in result['买入信号']['买入信号列表']:
        print(f"  {signal}")
    if result['买入信号']['买入信号数量'] == 0:
        print("  无")
    
    print(f"\n【卖出信号】({result['卖出信号']['卖出信号数量']}条)")
    for signal in result['卖出信号']['卖出信号列表']:
        print(f"  {signal}")
    if result['卖出信号']['卖出信号数量'] == 0:
        print("  无")
    
    print(f"\n【操作建议】")
    print(f"建议操作: {result['操作建议']['信号类型']}")
    print(f"操作行动: {result['操作建议']['操作行动']}")
    print(f"建议仓位: {result['操作建议']['建议仓位']}")
    
    latest_price = result['最新价']
    print(f"止损位: {round(latest_price * 0.95, 2)} 元 (-5%)")
    print(f"止盈位: {round(latest_price * 1.12, 2)} 元 (+12%)")
    
    print(f"\n【风险提示】")
    print("- 本分析仅供参考，不构成投资建议")
    print("- 请结合市场整体环境和个股基本面综合判断")
    print("- 严格执行止损纪律，控制风险")
    
    print(f"\n{'='*60}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="个股量价分析工具")
    parser.add_argument("--stock", "-s", type=str, help="股票代码（如 000001）")
    parser.add_argument("--stocks", type=str, help="多个股票代码，用逗号分隔")
    parser.add_argument("--days", "-d", type=int, default=60, help="分析天数，默认60天")
    parser.add_argument("--output", "-o", type=str, help="输出文件路径（JSON格式）")
    
    args = parser.parse_args()
    
    if not args.stock and not args.stocks:
        print("❌ 请指定股票代码，使用 --stock 或 --stocks 参数")
        print("示例: uv run python analyze_stock.py --stock 000001 --days 60")
        sys.exit(1)
    
    stocks = []
    if args.stock:
        stocks.append(args.stock)
    if args.stocks:
        stocks.extend([s.strip() for s in args.stocks.split(",")])
    
    results = []
    for stock in stocks:
        result = analyze_stock(stock, args.days)
        if result:
            results.append(result)
            print_analysis_report(result)
    
    if args.output and results:
        import json
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"✅ 分析结果已保存到: {args.output}")
