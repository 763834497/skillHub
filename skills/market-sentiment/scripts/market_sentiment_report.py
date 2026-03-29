"""
市场人气综合分析报告
===================
整合三大指标，生成综合人气评分和操作建议。
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from analyze_advance_decline import analyze_advance_decline
from analyze_volume_sentiment import analyze_volume_sentiment
from analyze_limit_updown import analyze_limit_updown
from datetime import datetime


def generate_market_sentiment_report():
    """
    生成市场人气综合分析报告
    
    返回:
        dict: 综合分析结果
    """
    print()
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 18 + "📊 中国股票市场人气分析报告 📊" + " " * 18 + "║")
    print("╚" + "═" * 68 + "╝")
    print()
    print(f"📅 分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    result = {
        "报告时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "指标一": None,
        "指标二": None,
        "指标三": None,
        "综合得分": 0,
        "人气等级": None,
        "操作建议": None,
    }
    
    print("┌" + "─" * 68 + "┐")
    print("│" + " " * 68 + "│")
    print("│  📈 指标一：涨跌家数 vs 大盘方向" + " " * 35 + "│")
    print("│" + " " * 68 + "│")
    print("└" + "─" * 68 + "┘")
    try:
        indicator1 = analyze_advance_decline()
        result["指标一"] = indicator1
    except Exception as e:
        print(f"❌ 指标一分析失败: {e}")
        indicator1 = {"得分": 50}
    print()
    
    print("┌" + "─" * 68 + "┐")
    print("│" + " " * 68 + "│")
    print("│  💰 指标二：成交量 / 换手率 / 融资余额" + " " * 30 + "│")
    print("│" + " " * 68 + "│")
    print("└" + "─" * 68 + "┘")
    try:
        indicator2 = analyze_volume_sentiment()
        result["指标二"] = indicator2
    except Exception as e:
        print(f"❌ 指标二分析失败: {e}")
        indicator2 = {"得分": 50}
    print()
    
    print("┌" + "─" * 68 + "┐")
    print("│" + " " * 68 + "│")
    print("│  🔴 指标三：涨停跌停数量分析" + " " * 39 + "│")
    print("│" + " " * 68 + "│")
    print("└" + "─" * 68 + "┘")
    try:
        indicator3 = analyze_limit_updown()
        result["指标三"] = indicator3
    except Exception as e:
        print(f"❌ 指标三分析失败: {e}")
        indicator3 = {"得分": 50}
    print()
    
    score1 = indicator1.get("得分", 50)
    score2 = indicator2.get("得分", 50)
    score3 = indicator3.get("得分", 50)
    
    total_score = int(score1 * 0.40 + score2 * 0.35 + score3 * 0.25)
    result["综合得分"] = total_score
    
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 68 + "║")
    print("║" + " " * 20 + "📊 综合评分结果 📊" + " " * 28 + "║")
    print("║" + " " * 68 + "║")
    print("╚" + "═" * 68 + "╝")
    print()
    
    print(f"  指标一（涨跌家数）: {score1} 分  (权重 40%)")
    print(f"  指标二（量能融资）: {score2} 分  (权重 35%)")
    print(f"  指标三（涨跌停）  : {score3} 分  (权重 25%)")
    print()
    print(f"  ┌────────────────────────────────────┐")
    print(f"  │  📈 综合得分: {total_score:3d} 分               │")
    print(f"  └────────────────────────────────────┘")
    print()
    
    if total_score >= 80:
        level = "🔥 极度火热"
        advice = "市场情绪亢奋，赚钱效应明显。注意过热风险，警惕短期回调。可适当参与，但需控制仓位，设置止盈止损。"
        emoji = "🔥"
    elif total_score >= 60:
        level = "✅ 人气旺盛"
        advice = "市场情绪积极，资金活跃度高。适合精选优质股进行短线操作，但仍需注意风险控制。"
        emoji = "✅"
    elif total_score >= 40:
        level = "🟡 人气一般"
        advice = "市场情绪中性，多空分歧较大。建议谨慎操作，控制仓位，等待市场方向明确。"
        emoji = "🟡"
    elif total_score >= 20:
        level = "⚠️ 人气低迷"
        advice = "市场情绪消极，交投清淡。建议观望为主，等待市场企稳信号。"
        emoji = "⚠️"
    else:
        level = "❄️ 极度冰冷"
        advice = "市场情绪冰冷，风险较大。建议空仓等待，不要盲目抄底。"
        emoji = "❄️"
    
    result["人气等级"] = level
    result["操作建议"] = advice
    
    print("┌" + "─" * 68 + "┐")
    print("│" + " " * 68 + "│")
    print(f"│  {emoji} 人气等级: {level}" + " " * (68 - len(f"  {emoji} 人气等级: {level}") - 1) + "│")
    print("│" + " " * 68 + "│")
    print("└" + "─" * 68 + "┘")
    print()
    
    print("💡 操作建议:")
    print("-" * 68)
    print(f"  {advice}")
    print()
    
    print("┌" + "─" * 68 + "┐")
    print("│  📋 详细指标分析" + " " * 51 + "│")
    print("└" + "─" * 68 + "┘")
    print()
    
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 22 + "📊 关键数据摘要 📊" + " " * 26 + "║")
    print("╚" + "═" * 68 + "╝")
    print()
    
    if result["指标一"]:
        i1 = result["指标一"]
        print("【涨跌家数】")
        if i1.get("大盘方向"):
            print(f"  大盘方向: {i1['大盘方向']} ({i1.get('大盘涨跌幅', 'N/A')}%)")
        print(f"  上涨家数: {i1.get('上涨家数', 'N/A')} 只")
        print(f"  下跌家数: {i1.get('下跌家数', 'N/A')} 只")
        print(f"  涨跌比: {i1.get('涨跌比', 'N/A')}%")
        print()
    
    if result["指标二"]:
        i2 = result["指标二"]
        print("【量能融资】")
        print(f"  两市成交额: {i2.get('成交额', 'N/A')}")
        if isinstance(i2.get("换手率统计"), dict):
            ts = i2["换手率统计"]
            print(f"  平均换手率: {ts.get('平均换手率', 'N/A')}")
            print(f"  高换手个股(>20%): {ts.get('高换手个股(>20%)', 'N/A')} 只")
        print(f"  融资余额: {i2.get('融资余额', 'N/A')}")
        print(f"  融资变动: {i2.get('融资变动', 'N/A')}")
        print()
    
    if result["指标三"]:
        i3 = result["指标三"]
        print("【涨跌停】")
        print(f"  涨停数量: {i3.get('涨停数量', 'N/A')} 只")
        print(f"  跌停数量: {i3.get('跌停数量', 'N/A')} 只")
        print(f"  涨跌停比: {i3.get('涨跌停比', 'N/A')}")
        print()
    
    print("┌" + "─" * 68 + "┐")
    print("│  📋 详细指标分析" + " " * 51 + "│")
    print("└" + "─" * 68 + "┘")
    print()
    
    if result["指标一"]:
        print("【指标一：涨跌家数】")
        i1 = result["指标一"]
        if i1.get("大盘方向"):
            print(f"  大盘方向: {i1['大盘方向']} ({i1.get('大盘涨跌幅', 'N/A')}%)")
        print(f"  上涨家数: {i1.get('上涨家数', 'N/A')}")
        print(f"  下跌家数: {i1.get('下跌家数', 'N/A')}")
        print(f"  涨跌比: {i1.get('涨跌比', 'N/A')}%")
        if i1.get("人气判断"):
            print(f"  判断: {i1['人气判断']}")
        print()
    
    if result["指标二"]:
        print("【指标二：量能融资】")
        i2 = result["指标二"]
        print(f"  成交额: {i2.get('成交额', 'N/A')}")
        if isinstance(i2.get("换手率统计"), dict):
            ts = i2["换手率统计"]
            print(f"  平均换手率: {ts.get('平均换手率', 'N/A')}")
            print(f"  高换手个股: {ts.get('高换手个股(>20%)', 'N/A')} 只")
        print(f"  融资余额: {i2.get('融资余额', 'N/A')}")
        print(f"  融资变动: {i2.get('融资变动', 'N/A')}")
        if i2.get("人气判断"):
            print(f"  判断: {i2['人气判断']}")
        print()
    
    if result["指标三"]:
        print("【指标三：涨跌停】")
        i3 = result["指标三"]
        print(f"  涨停数量: {i3.get('涨停数量', 'N/A')} 只")
        print(f"  跌停数量: {i3.get('跌停数量', 'N/A')} 只")
        print(f"  涨跌停比: {i3.get('涨跌停比', 'N/A')}")
        if i3.get("人气判断"):
            print(f"  判断: {i3['人气判断']}")
        print()
    
    print("=" * 70)
    print("⚠️  免责声明: 本报告仅供参考，不构成投资建议。投资有风险，入市需谨慎。")
    print("=" * 70)
    
    return result


if __name__ == "__main__":
    report = generate_market_sentiment_report()
