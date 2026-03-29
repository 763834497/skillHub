"""
指标三：涨停跌停数量分析
========================
统计沪深市场涨停跌停数量，判断市场极端情绪。
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fetch_market_data import get_limit_up_pool, get_limit_down_pool, get_limit_up_history
from datetime import datetime


def analyze_limit_updown():
    """
    分析涨停跌停数量，评估市场极端情绪
    
    返回:
        dict: 包含分析结果和评分
    """
    print("=" * 60)
    print("📊 指标三：涨停跌停数量分析")
    print("=" * 60)
    print()
    
    result = {
        "指标名称": "涨跌停",
        "分析时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "涨停数量": 0,
        "跌停数量": 0,
        "涨跌停比": None,
        "历史对比": None,
        "人气判断": None,
        "操作建议": None,
        "得分": 0,
    }
    
    print("【一、当日涨跌停统计】")
    print("-" * 60)
    try:
        zt_df = get_limit_up_pool()
        dt_df = get_limit_down_pool()
        
        zt_count = len(zt_df) if zt_df is not None and not zt_df.empty else 0
        dt_count = len(dt_df) if dt_df is not None and not dt_df.empty else 0
        
        result["涨停数量"] = zt_count
        result["跌停数量"] = dt_count
        
        print(f"🔴 今日涨停: {zt_count} 只")
        print(f"🟢 今日跌停: {dt_count} 只")
        
        if zt_count + dt_count > 0:
            ratio = zt_count / (zt_count + dt_count) * 100
            result["涨跌停比"] = f"{ratio:.1f}%"
            print(f"📊 涨跌停比: {ratio:.1f}%")
        
    except Exception as e:
        print(f"⚠️ 获取涨跌停数据失败: {e}")
    
    print()
    
    print("【二、历史对比分析】")
    print("-" * 60)
    try:
        history = get_limit_up_history(days=14)
        
        if history and len(history) > 0:
            avg_zt = sum(h["涨停数"] for h in history) / len(history)
            avg_dt = sum(h["跌停数"] for h in history) / len(history)
            
            print(f"📈 近14日平均涨停: {avg_zt:.1f} 只")
            print(f"📉 近14日平均跌停: {avg_dt:.1f} 只")
            
            current_zt = result["涨停数量"]
            current_dt = result["跌停数量"]
            
            if avg_zt > 0:
                zt_change = ((current_zt - avg_zt) / avg_zt) * 100
                print(f"  涨停数较均值: {zt_change:+.1f}%")
            
            if avg_dt > 0:
                dt_change = ((current_dt - avg_dt) / avg_dt) * 100
                print(f"  跌停数较均值: {dt_change:+.1f}%")
            
            result["历史对比"] = {
                "平均涨停": f"{avg_zt:.1f}只",
                "平均跌停": f"{avg_dt:.1f}只",
                "涨停变化": f"{zt_change:+.1f}%" if avg_zt > 0 else "N/A",
                "跌停变化": f"{dt_change:+.1f}%" if avg_dt > 0 else "N/A",
            }
            
            score = calculate_limit_score(current_zt, current_dt, avg_zt, avg_dt)
            result["得分"] = score
            
        else:
            print("⚠️ 未获取到历史数据，使用默认评分")
            score = calculate_simple_score(result["涨停数量"], result["跌停数量"])
            result["得分"] = score
            
    except Exception as e:
        print(f"⚠️ 历史对比分析失败: {e}")
        score = calculate_simple_score(result["涨停数量"], result["跌停数量"])
        result["得分"] = score
    
    print()
    
    if result["得分"] >= 70:
        result["人气判断"] = "✅ 赚钱效应好 - 涨停活跃，市场人气旺盛"
        result["操作建议"] = "市场赚钱效应明显，可积极参与短线"
    elif result["得分"] >= 50:
        result["人气判断"] = "🟡 人气一般 - 涨停数量适中"
        result["操作建议"] = "市场情绪平稳，谨慎操作"
    else:
        result["人气判断"] = "⚠️ 亏钱效应大 - 跌停较多，人气低迷"
        result["操作建议"] = "市场风险较大，建议观望"
    
    print("=" * 60)
    print(f"🎯 人气判断: {result['人气判断']}")
    print(f"💡 操作建议: {result['操作建议']}")
    print(f"📈 指标得分: {result['得分']}/100")
    print("=" * 60)
    
    return result


def calculate_limit_score(current_zt, current_dt, avg_zt, avg_dt):
    """
    根据涨停跌停数量和历史均值计算得分
    
    参数:
        current_zt: 当前涨停数
        current_dt: 当前跌停数
        avg_zt: 平均涨停数
        avg_dt: 平均跌停数
    
    返回:
        int: 得分 (0-100)
    """
    score = 50
    
    if current_zt > avg_zt * 1.5:
        score += 20
    elif current_zt > avg_zt:
        score += 10
    elif current_zt < avg_zt * 0.5:
        score -= 10
    
    if current_dt < avg_dt * 0.5:
        score += 15
    elif current_dt < avg_dt:
        score += 5
    elif current_dt > avg_dt * 1.5:
        score -= 20
    elif current_dt > avg_dt:
        score -= 10
    
    if current_zt + current_dt > 0:
        ratio = current_zt / (current_zt + current_dt)
        if ratio > 0.8:
            score += 10
        elif ratio > 0.6:
            score += 5
        elif ratio < 0.2:
            score -= 15
        elif ratio < 0.4:
            score -= 8
    
    return max(0, min(100, score))


def calculate_simple_score(zt_count, dt_count):
    """
    简单评分（无历史数据时使用）
    
    参数:
        zt_count: 涨停数
        dt_count: 跌停数
    
    返回:
        int: 得分 (0-100)
    """
    score = 50
    
    if zt_count >= 100:
        score += 30
    elif zt_count >= 50:
        score += 20
    elif zt_count >= 20:
        score += 10
    
    if dt_count >= 100:
        score -= 30
    elif dt_count >= 50:
        score -= 20
    elif dt_count >= 20:
        score -= 10
    
    if zt_count + dt_count > 0:
        ratio = zt_count / (zt_count + dt_count)
        score = int(score * ratio + 50 * (1 - ratio))
    
    return max(0, min(100, score))


if __name__ == "__main__":
    result = analyze_limit_updown()
    print()
    print("📋 分析结果摘要:")
    for key, value in result.items():
        if value is not None:
            print(f"  {key}: {value}")
